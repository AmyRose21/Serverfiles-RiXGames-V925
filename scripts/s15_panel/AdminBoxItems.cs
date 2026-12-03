using System;
using System.Collections.Generic;
using System.Globalization;
using System.Reflection;
using System.Runtime.ExceptionServices;
using System.Threading.Tasks;
using MySqlConnector;

namespace RakionServer.Admin;

// S15 — AdminBoxItems: the panel's item storage was reading/writing the LEGACY
// `itembox` table, but the World server migrates itembox -> useriteminfo at
// every boot and DELETES the migrated rows, so the panel's "Almacén" was
// always empty and added items only appeared after a world restart.
// This helper reads/writes the REAL inventory (useriteminfo):
//   * characterid=0  -> the account storage box (the player's inventory)
//   * characterid=X  -> items EQUIPPED on character X (slot = equip cell)
// All writes go through AdminDb.ExecuteAuditedBatchAsync (reflection: it is
// private) so permission checks + the admin_audit trail keep working.
// The `level` column of useriteminfo is the item level: equipment shows it as
// the +N enchant (0..+20), creatures (itemid 8000..8999) as Nv 1..99.
public static class AdminBoxItems
{
    private const BindingFlags All = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;

    // Row for the editor page: useriteminfo row id, item id, cell, level, iteminfo type.
    public sealed record InvRow(int Id, int ItemId, int Slot, int Level, int Type);

    public static bool IsCreature(int itemId)
    {
        return itemId >= 8000 && itemId <= 8999;
    }

    public static int ClampLevel(int itemId, int level)
    {
        if (IsCreature(itemId))
        {
            return Math.Clamp(level, 1, 99);
        }
        return Math.Clamp(level, 0, 20);
    }

    public static string LevelLabel(int itemId, int level)
    {
        if (IsCreature(itemId))
        {
            return "Nv " + Math.Max(1, level).ToString(CultureInfo.InvariantCulture);
        }
        return level > 0 ? "+" + level.ToString(CultureInfo.InvariantCulture) : "—";
    }

    // ---- ADD (replaces AdminDb.AddItemBoxAsync: itembox -> useriteminfo) ----
    // Mirrors the World server's InsertInventoryItemAsync exactly: free cell
    // in 0..119, creature level 1 / other 0, item_sn = 8000000 + row id in the
    // same transaction, permanent (limittime=0), audited.
    public static async Task AddItemAsync(AdminDb db, int giId, int itemId, string reason)
    {
        if (db == null)
        {
            throw new ArgumentNullException("db");
        }
        if (giId <= 0)
        {
            throw new InvalidOperationException("Esta cuenta no tiene un perfil de juego.");
        }
        string details = "item=" + itemId.ToString(CultureInfo.InvariantCulture) + ";storage=useriteminfo";
        string snapshot = "SELECT id,itemid,slot,level FROM useriteminfo WHERE userid="
            + giId.ToString(CultureInfo.InvariantCulture) + " AND characterid=0 ORDER BY id FOR UPDATE";
        int capturedGiId = giId;
        int capturedItemId = itemId;
        await InvokeBatchAsync(db, AdminPermission.InventoryWrite, "inventory.add",
            giId.ToString(CultureInfo.InvariantCulture), reason, details, snapshot,
            async (c, t) =>
            {
                // Canonical serial repair (mirrors the world server's boot
                // normalization): any drifted serial goes back to 8000000+id,
                // so the new row's serial can never collide. Normally matches
                // zero rows on a healthy live DB (no extra locks).
                MySqlCommand fix = new MySqlCommand("UPDATE useriteminfo SET item_sn=8000000+id WHERE item_sn<>8000000+id", c, t);
                try
                {
                    await fix.ExecuteNonQueryAsync();
                }
                finally
                {
                    await fix.DisposeAsync();
                }
                HashSet<int> occupied = new HashSet<int>();
                MySqlCommand q = new MySqlCommand("SELECT slot FROM useriteminfo WHERE userid=@u AND characterid=0", c, t);
                try
                {
                    q.Parameters.AddWithValue("@u", capturedGiId);
                    using MySqlDataReader r = await q.ExecuteReaderAsync();
                    while (await r.ReadAsync())
                    {
                        occupied.Add(r.GetInt32(0));
                    }
                }
                finally
                {
                    await q.DisposeAsync();
                }
                int slot = -1;
                for (int i = 0; i < 120; i++)
                {
                    if (!occupied.Contains(i))
                    {
                        slot = i;
                        break;
                    }
                }
                if (slot < 0)
                {
                    throw new InvalidOperationException("El almacén está lleno (120 casillas).");
                }
                int level = IsCreature(capturedItemId) ? 1 : 0;
                long rowId;
                MySqlCommand ins = new MySqlCommand(
                    "INSERT INTO useriteminfo(userid,characterid,itemid,item_sn,sn_type,level,limittime,periodstart,slot,exp) VALUES (@u,0,@item,0,3,@level,@limit,@start,@slot,@exp)",
                    c, t);
                try
                {
                    ins.Parameters.AddWithValue("@u", capturedGiId);
                    ins.Parameters.AddWithValue("@item", capturedItemId);
                    ins.Parameters.AddWithValue("@level", level);
                    ins.Parameters.AddWithValue("@limit", 0);
                    ins.Parameters.AddWithValue("@start", 0);
                    ins.Parameters.AddWithValue("@slot", slot);
                    ins.Parameters.AddWithValue("@exp", 0L);
                    await ins.ExecuteNonQueryAsync();
                    rowId = ins.LastInsertedId;
                }
                finally
                {
                    await ins.DisposeAsync();
                }
                MySqlCommand ser = new MySqlCommand("UPDATE useriteminfo SET item_sn=8000000+id WHERE id=@row", c, t);
                try
                {
                    ser.Parameters.AddWithValue("@row", rowId);
                    if (await ser.ExecuteNonQueryAsync() != 1)
                    {
                        throw new InvalidOperationException("Error al atribuir serial al objeto.");
                    }
                }
                finally
                {
                    await ser.DisposeAsync();
                }
            });
    }

    // ---- REMOVE (replaces AdminDb.DeleteBoxItemAsync: itembox -> useriteminfo) ----
    // Only storage rows (characterid=0) can be deleted from the panel;
    // equipped rows are protected by the WHERE.
    public static async Task DeleteItemAsync(AdminDb db, int rowId, string reason)
    {
        if (db == null)
        {
            throw new ArgumentNullException("db");
        }
        string details = "useriteminfo=removed";
        string snapshot = "SELECT id,itemid,slot,level,characterid FROM useriteminfo WHERE id="
            + rowId.ToString(CultureInfo.InvariantCulture) + " FOR UPDATE";
        int capturedRowId = rowId;
        await InvokeBatchAsync(db, AdminPermission.InventoryWrite, "inventory.remove",
            rowId.ToString(CultureInfo.InvariantCulture), reason, details, snapshot,
            async (c, t) =>
            {
                MySqlCommand cmd = new MySqlCommand("DELETE FROM useriteminfo WHERE id=@row AND characterid=0", c, t);
                try
                {
                    cmd.Parameters.AddWithValue("@row", capturedRowId);
                    if (await cmd.ExecuteNonQueryAsync() != 1)
                    {
                        throw new InvalidOperationException("El objeto ya no existe o no está en el almacén (¿está equipado?).");
                    }
                }
                finally
                {
                    await cmd.DisposeAsync();
                }
            });
    }

    // ---- LEVEL EDITOR (+0..+20 equipment / Nv 1..99 creatures) ----
    // Resets the enchant EXP for non-creatures (a manual level set starts the
    // enchant progress from zero); creatures keep their XP.
    public static async Task SetItemLevelAsync(AdminDb db, int giId, int rowId, int itemId, int newLevel, string reason)
    {
        if (db == null)
        {
            throw new ArgumentNullException("db");
        }
        if (giId <= 0)
        {
            throw new InvalidOperationException("Esta cuenta no tiene un perfil de juego.");
        }
        int level = ClampLevel(itemId, newLevel);
        string details = "row=" + rowId.ToString(CultureInfo.InvariantCulture)
            + ";item=" + itemId.ToString(CultureInfo.InvariantCulture)
            + ";level=" + level.ToString(CultureInfo.InvariantCulture);
        string snapshot = "SELECT id,itemid,slot,level,characterid FROM useriteminfo WHERE id="
            + rowId.ToString(CultureInfo.InvariantCulture) + " FOR UPDATE";
        int capturedRowId = rowId;
        int capturedLevel = level;
        await InvokeBatchAsync(db, AdminPermission.InventoryWrite, "inventory.level",
            giId.ToString(CultureInfo.InvariantCulture), reason, details, snapshot,
            async (c, t) =>
            {
                MySqlCommand cmd = new MySqlCommand(
                    "UPDATE useriteminfo SET level=@l, exp=IF(itemid BETWEEN 8000 AND 8999, exp, 0) WHERE id=@row",
                    c, t);
                try
                {
                    cmd.Parameters.AddWithValue("@l", capturedLevel);
                    cmd.Parameters.AddWithValue("@row", capturedRowId);
                    if (await cmd.ExecuteNonQueryAsync() != 1)
                    {
                        throw new InvalidOperationException("El objeto cambió durante la transacción.");
                    }
                }
                finally
                {
                    await cmd.DisposeAsync();
                }
            });
    }

    // ---- READS for the editor page ----
    public static async Task<List<InvRow>> ListInventoryAsync(AdminDb db, int giId)
    {
        List<InvRow> rows = new List<InvRow>();
        if (db == null || giId <= 0)
        {
            return rows;
        }
        MySqlConnection c = await OpenConnectionAsync(db);
        try
        {
            MySqlCommand cmd = new MySqlCommand(
                "SELECT ui.id, ui.itemid, ui.slot, ui.level, IFNULL(ii.type,-1) FROM useriteminfo ui LEFT JOIN iteminfo ii ON ii.id=ui.itemid WHERE ui.userid=@u AND ui.characterid=0 ORDER BY ui.slot, ui.id",
                c);
            try
            {
                cmd.Parameters.AddWithValue("@u", giId);
                using MySqlDataReader r = await cmd.ExecuteReaderAsync();
                while (await r.ReadAsync())
                {
                    rows.Add(new InvRow(r.GetInt32(0), r.GetInt32(1), r.GetInt32(2), r.GetInt32(3), r.GetInt32(4)));
                }
            }
            finally
            {
                await cmd.DisposeAsync();
            }
        }
        finally
        {
            await c.DisposeAsync();
        }
        return rows;
    }

    public static async Task<List<InvRow>> ListEquipRowsAsync(AdminDb db, int charId)
    {
        List<InvRow> rows = new List<InvRow>();
        if (db == null || charId <= 0)
        {
            return rows;
        }
        MySqlConnection c = await OpenConnectionAsync(db);
        try
        {
            MySqlCommand cmd = new MySqlCommand(
                "SELECT ui.id, ui.itemid, ui.slot, ui.level, IFNULL(ii.type,-1) FROM useriteminfo ui LEFT JOIN iteminfo ii ON ii.id=ui.itemid WHERE ui.characterid=@c ORDER BY ui.slot, ui.id",
                c);
            try
            {
                cmd.Parameters.AddWithValue("@c", charId);
                using MySqlDataReader r = await cmd.ExecuteReaderAsync();
                while (await r.ReadAsync())
                {
                    rows.Add(new InvRow(r.GetInt32(0), r.GetInt32(1), r.GetInt32(2), r.GetInt32(3), r.GetInt32(4)));
                }
            }
            finally
            {
                await cmd.DisposeAsync();
            }
        }
        finally
        {
            await c.DisposeAsync();
        }
        return rows;
    }

    // ---- reflection into AdminDb internals ----
    private static async Task InvokeBatchAsync(AdminDb db, AdminPermission permission, string action, string target, string reason, string details, string snapshotSql, Func<MySqlConnection, MySqlTransaction, Task> mutation)
    {
        MethodInfo mi = typeof(AdminDb).GetMethod("ExecuteAuditedBatchAsync", All);
        if (mi == null)
        {
            throw new MissingMethodException("AdminDb.ExecuteAuditedBatchAsync");
        }
        object result;
        try
        {
            result = mi.Invoke(db, new object[] { permission, action, target, reason, details, snapshotSql, mutation, null });
        }
        catch (TargetInvocationException tie) when (tie.InnerException != null)
        {
            ExceptionDispatchInfo.Capture(tie.InnerException).Throw();
            throw;
        }
        if (result is Task task)
        {
            try
            {
                await task.ConfigureAwait(false);
            }
            catch (Exception inner)
            {
                // unwrap the async TargetInvocationException thrown after await
                if (inner is TargetInvocationException tie2 && tie2.InnerException != null)
                {
                    ExceptionDispatchInfo.Capture(tie2.InnerException).Throw();
                }
                throw;
            }
        }
        else
        {
            throw new InvalidOperationException("ExecuteAuditedBatchAsync devolvió algo inesperado.");
        }
    }

    private static async Task<MySqlConnection> OpenConnectionAsync(AdminDb db)
    {
        MethodInfo mi = typeof(AdminDb).GetMethod("OpenAsync", All);
        if (mi == null)
        {
            throw new MissingMethodException("AdminDb.OpenAsync");
        }
        object result;
        try
        {
            result = mi.Invoke(db, Array.Empty<object>());
        }
        catch (TargetInvocationException tie) when (tie.InnerException != null)
        {
            ExceptionDispatchInfo.Capture(tie.InnerException).Throw();
            throw;
        }
        if (result is Task<MySqlConnection> task)
        {
            return await task.ConfigureAwait(false);
        }
        throw new InvalidOperationException("AdminDb.OpenAsync devolvió algo inesperado.");
    }
}
