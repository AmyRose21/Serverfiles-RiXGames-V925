using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Components;
using Microsoft.AspNetCore.Components.Rendering;
using Microsoft.AspNetCore.Components.Web;
using Microsoft.AspNetCore.Hosting;

namespace RakionServer.Admin.Components.Pages;

// S15 — AccountItemsEditor: full item manager for an account at
// /account/{Id}/items — the missing inventory + level editor.
//   * EQUIPPED list (useriteminfo WHERE characterid=<active char>) with the
//     item's level (+0..+20 equipment, Nv 1..99 creatures) and an inline
//     "save level" per row.
//   * INVENTORY list (characterid=0 — the real storage the game reads) with
//     the same level editor + remove.
//   * Add by item id (goes straight into useriteminfo, no world restart
//     needed, audited like every other panel mutation).
// The route/component discovery works because this type lives in the same
// assembly as Program (Router AppAssembly) after the merge.
[Authorize]
[Route("/account/{Id}/items")]
public class AccountItemsEditor : ComponentBase
{
    private sealed class __PrivateComponentRenderModeAttribute : RenderModeAttribute
    {
        private static IComponentRenderMode ModeImpl => RenderMode.InteractiveServer;

        public override IComponentRenderMode Mode => ModeImpl;
    }

    private AccountRow? _acc;

    private CharFull? _char;

    private List<AdminBoxItems.InvRow> _inv = new List<AdminBoxItems.InvRow>();

    private List<AdminBoxItems.InvRow> _equip = new List<AdminBoxItems.InvRow>();

    private Dictionary<int, int> _levelEdits = new Dictionary<int, int>();

    private HashSet<int> _icons = new HashSet<int>();

    private string? _msg;

    private string? _msgKind;

    private int _addId;

    [Parameter]
    public string Id { get; set; } = "";

    [Inject]
    private AdminDb Db { get; set; }

    [Inject]
    private ItemNames Names { get; set; }

    [Inject]
    private Lang L { get; set; }

    [Inject]
    private IWebHostEnvironment Env { get; set; }

    protected override async Task OnParametersSetAsync()
    {
        LoadIcons();
        await Reload();
    }

    private void LoadIcons()
    {
        _icons = new HashSet<int>();
        try
        {
            string path = Path.Combine(Env.WebRootPath ?? "", "icons");
            if (!Directory.Exists(path))
            {
                return;
            }
            foreach (string file in Directory.EnumerateFiles(path, "*.png"))
            {
                if (int.TryParse(Path.GetFileNameWithoutExtension(file), out int id))
                {
                    _icons.Add(id);
                }
            }
        }
        catch
        {
        }
    }

    private async Task Reload()
    {
        _acc = await Db.GetAccountAsync(Id);
        if (_acc == null)
        {
            return;
        }
        if (_acc.GiId > 0)
        {
            _inv = await AdminBoxItems.ListInventoryAsync(Db, _acc.GiId);
            _char = await Db.GetActiveCharAsync(_acc.GiId);
            if (_char != null && _char.Id > 0)
            {
                _equip = await AdminBoxItems.ListEquipRowsAsync(Db, _char.Id);
            }
            else
            {
                _equip = new List<AdminBoxItems.InvRow>();
            }
            _levelEdits = new Dictionary<int, int>();
            foreach (AdminBoxItems.InvRow row in _inv)
            {
                _levelEdits[row.Id] = AdminBoxItems.ClampLevel(row.ItemId, row.Level);
            }
            foreach (AdminBoxItems.InvRow row in _equip)
            {
                if (!_levelEdits.ContainsKey(row.Id))
                {
                    _levelEdits[row.Id] = AdminBoxItems.ClampLevel(row.ItemId, row.Level);
                }
            }
        }
        else
        {
            _inv = new List<AdminBoxItems.InvRow>();
            _equip = new List<AdminBoxItems.InvRow>();
            _char = null;
            _levelEdits = new Dictionary<int, int>();
        }
    }

    private int LevelEdit(int rowId, int fallback)
    {
        int value;
        return _levelEdits.TryGetValue(rowId, out value) ? value : fallback;
    }

    private void SetLevelEdit(int rowId, int value)
    {
        _levelEdits[rowId] = value;
    }

    private async Task SaveLevel(int rowId, int itemId)
    {
        if (_acc == null || _acc.GiId <= 0)
        {
            Err(L.T("Esta cuenta no tiene un perfil de juego.", "This account has no game profile."));
            return;
        }
        int level = LevelEdit(rowId, 0);
        try
        {
            await AdminBoxItems.SetItemLevelAsync(Db, _acc.GiId, rowId, itemId, level, "");
            Ok(L.T("Nivel guardado: {0} {1}.", "Level saved: {0} {1}.",
                Names.Get(itemId) ?? ("#" + itemId.ToString(CultureInfo.InvariantCulture)),
                AdminBoxItems.LevelLabel(itemId, AdminBoxItems.ClampLevel(itemId, level))));
            await Reload();
        }
        catch (Exception ex)
        {
            Err(ex.Message);
        }
    }

    private async Task RemoveItem(int rowId)
    {
        if (_acc == null || _acc.GiId <= 0)
        {
            Err(L.T("Esta cuenta no tiene un perfil de juego.", "This account has no game profile."));
            return;
        }
        try
        {
            await AdminBoxItems.DeleteItemAsync(Db, rowId, "");
            Ok(L.T("Objeto eliminado del almacén.", "Item removed from storage."));
            await Reload();
        }
        catch (Exception ex)
        {
            Err(ex.Message);
        }
    }

    private async Task AddItem(int itemId)
    {
        if (_acc == null || _acc.GiId <= 0)
        {
            Err(L.T("Esta cuenta no tiene un perfil de juego.", "This account has no game profile."));
            return;
        }
        if (itemId <= 0)
        {
            Err(L.T("Escribe un ID de objeto.", "Enter an item id."));
            return;
        }
        try
        {
            await AdminBoxItems.AddItemAsync(Db, _acc.GiId, itemId, "");
            Ok(L.T("Objeto {0} agregado al almacén.", "Item {0} added to storage.", itemId));
            await Reload();
        }
        catch (Exception ex)
        {
            Err(ex.Message);
        }
    }

    private async Task AddById()
    {
        if (_addId > 0)
        {
            await AddItem(_addId);
        }
    }

    private void Ok(string m)
    {
        _msg = m;
        _msgKind = "ok";
    }

    private void Err(string m)
    {
        _msg = m;
        _msgKind = "err";
    }

    protected override void BuildRenderTree(RenderTreeBuilder __builder)
    {
        __builder.OpenComponent<PageTitle>(0);
        __builder.AddAttribute(1, "ChildContent", (RenderFragment)delegate (RenderTreeBuilder __b0)
        {
            __b0.AddContent(2, Id);
            __b0.AddMarkupContent(3, " · objetos · RiXGames");
        });
        __builder.CloseComponent();
        __builder.AddMarkupContent(4, "\r\n");
        __builder.OpenElement(5, "div");
        __builder.AddAttribute(6, "class", "page-head");
        __builder.OpenElement(7, "div");
        __builder.OpenElement(8, "h1");
        __builder.OpenElement(9, "a");
        __builder.AddAttribute(10, "href", "/accounts");
        __builder.AddContent(11, L.T("Cuentas", "Accounts"));
        __builder.CloseElement();
        __builder.AddMarkupContent(12, " › ");
        __builder.OpenElement(13, "a");
        __builder.AddAttribute(14, "href", "/account/" + Id);
        __builder.AddContent(15, Id);
        __builder.CloseElement();
        __builder.AddMarkupContent(16, " › ");
        __builder.AddContent(17, L.T("Objetos", "Items"));
        __builder.CloseElement();
        __builder.CloseElement();
        __builder.CloseElement();
        if ((object?)_acc == null)
        {
            __builder.OpenElement(18, "div");
            __builder.AddAttribute(19, "class", "card");
            __builder.OpenElement(20, "p");
            __builder.AddAttribute(21, "class", "mut");
            __builder.AddContent(22, L.T("No encontramos esa cuenta.", "We couldn't find that account."));
            __builder.CloseElement();
            __builder.CloseElement();
            return;
        }
        if (_msg != null)
        {
            __builder.OpenElement(23, "div");
            __builder.AddAttribute(24, "class", "toast " + _msgKind);
            __builder.AddContent(25, _msg);
            __builder.CloseElement();
        }
        __builder.OpenElement(26, "div");
        __builder.AddAttribute(27, "class", "card");
        __builder.OpenElement(28, "p");
        __builder.AddAttribute(29, "class", "mut");
        __builder.AddContent(30, L.T("Inventario real de la cuenta (useriteminfo): equipado + almacén. Los niveles de objetos son el +N de encantamiento en equipo y el Nv de las criaturas.", "Real account inventory (useriteminfo): equipped + storage. Item levels are the +N enchant on equipment and creatures' Lv."));
        __builder.CloseElement();
        __builder.CloseElement();
        // ---------- EQUIPPED ----------
        __builder.OpenElement(31, "div");
        __builder.AddAttribute(32, "class", "card");
        __builder.OpenElement(33, "h2");
        __builder.AddContent(34, L.T("Equipado", "Equipped"));
        __builder.AddContent(35, " — ");
        __builder.AddContent(36, _char?.Name ?? "—");
        __builder.CloseElement();
        if (_equip.Count == 0)
        {
            __builder.OpenElement(37, "p");
            __builder.AddAttribute(38, "class", "mut");
            __builder.AddContent(39, L.T("Sin objetos equipados.", "No equipped items."));
            __builder.CloseElement();
        }
        else
        {
            __builder.OpenElement(40, "table");
            __builder.OpenElement(41, "thead");
            __builder.OpenElement(42, "tr");
            __builder.OpenElement(43, "th");
            __builder.AddContent(44, L.T("Ranura", "Slot"));
            __builder.CloseElement();
            __builder.OpenElement(45, "th");
            __builder.AddContent(46, L.T("Objeto", "Item"));
            __builder.CloseElement();
            __builder.OpenElement(47, "th");
            __builder.AddContent(48, L.T("Nivel", "Level"));
            __builder.CloseElement();
            __builder.OpenElement(49, "th");
            __builder.AddContent(50, L.T("Editar nivel (+0..+20 / Nv 1..99)", "Edit level (+0..+20 / Lv 1..99)"));
            __builder.CloseElement();
            __builder.CloseElement();
            __builder.CloseElement();
            __builder.OpenElement(51, "tbody");
            foreach (AdminBoxItems.InvRow row in _equip)
            {
                __builder.OpenElement(52, "tr");
                __builder.OpenElement(53, "td");
                __builder.AddContent(54, row.Slot);
                __builder.CloseElement();
                __builder.OpenElement(55, "td");
                __builder.OpenElement(56, "div");
                __builder.AddAttribute(57, "style", "display:flex;align-items:center;gap:6px;");
                if (_icons.Contains(row.ItemId))
                {
                    __builder.OpenElement(58, "img");
                    __builder.AddAttribute(59, "src", "/icons/" + row.ItemId.ToString(CultureInfo.InvariantCulture) + ".png");
                    __builder.AddAttribute(60, "class", "ico");
                    __builder.AddAttribute(61, "alt");
                    __builder.CloseElement();
                }
                __builder.OpenElement(62, "span");
                __builder.AddAttribute(63, "class", "iname");
                __builder.AddContent(64, Names.Get(row.ItemId) ?? ("#" + row.ItemId.ToString(CultureInfo.InvariantCulture)));
                __builder.CloseElement();
                __builder.OpenElement(65, "span");
                __builder.AddAttribute(66, "class", "ikind");
                __builder.AddContent(67, row.ItemId);
                __builder.AddMarkupContent(68, " · ");
                __builder.AddContent(69, ItemKind.Label(row.Type));
                __builder.CloseElement();
                __builder.CloseElement();
                __builder.CloseElement();
                __builder.OpenElement(70, "td");
                __builder.AddContent(71, AdminBoxItems.LevelLabel(row.ItemId, row.Level));
                __builder.CloseElement();
                __builder.OpenElement(72, "td");
                __builder.OpenElement(73, "input");
                __builder.AddAttribute(74, "type", "number");
                __builder.AddAttribute(75, "style", "width:70px;");
                __builder.AddAttribute(76, "value", BindConverter.FormatValue(LevelEdit(row.Id, row.Level), CultureInfo.InvariantCulture));
                __builder.AddAttribute(77, "onchange", EventCallback.Factory.CreateBinder(this, delegate (int __value)
                {
                    SetLevelEdit(row.Id, __value);
                }, LevelEdit(row.Id, row.Level), CultureInfo.InvariantCulture));
                __builder.SetUpdatesAttributeName("value");
                __builder.CloseElement();
                __builder.AddMarkupContent(78, " ");
                __builder.OpenElement(79, "button");
                __builder.AddAttribute(80, "class", "sec");
                __builder.AddAttribute(81, "onclick", EventCallback.Factory.Create<MouseEventArgs>(this, (Func<Task>)delegate
                {
                    return SaveLevel(row.Id, row.ItemId);
                }));
                __builder.AddContent(82, L.T("Guardar", "Save"));
                __builder.CloseElement();
                __builder.CloseElement();
                __builder.CloseElement();
            }
            __builder.CloseElement();
            __builder.CloseElement();
        }
        __builder.CloseElement();
        // ---------- INVENTORY ----------
        __builder.OpenElement(83, "div");
        __builder.AddAttribute(84, "class", "card");
        __builder.OpenElement(85, "h2");
        __builder.AddContent(86, L.T("Inventario", "Inventory"));
        __builder.AddContent(87, " — ");
        __builder.AddContent(88, (object)(_inv.Count.ToString(CultureInfo.InvariantCulture) + " " + L.T("objetos", "items")));
        __builder.CloseElement();
        if (_inv.Count == 0)
        {
            __builder.OpenElement(89, "p");
            __builder.AddAttribute(90, "class", "mut");
            __builder.AddContent(91, L.T("El almacén está vacío.", "Storage is empty."));
            __builder.CloseElement();
        }
        else
        {
            __builder.OpenElement(92, "table");
            __builder.OpenElement(93, "thead");
            __builder.OpenElement(94, "tr");
            __builder.OpenElement(95, "th");
            __builder.AddContent(96, L.T("Casilla", "Cell"));
            __builder.CloseElement();
            __builder.OpenElement(97, "th");
            __builder.AddContent(98, L.T("Objeto", "Item"));
            __builder.CloseElement();
            __builder.OpenElement(99, "th");
            __builder.AddContent(100, L.T("Nivel", "Level"));
            __builder.CloseElement();
            __builder.OpenElement(101, "th");
            __builder.AddContent(102, L.T("Editar nivel (+0..+20 / Nv 1..99)", "Edit level (+0..+20 / Lv 1..99)"));
            __builder.CloseElement();
            __builder.OpenElement(103, "th");
            __builder.AddContent(104, "");
            __builder.CloseElement();
            __builder.CloseElement();
            __builder.CloseElement();
            __builder.OpenElement(105, "tbody");
            foreach (AdminBoxItems.InvRow row in _inv)
            {
                __builder.OpenElement(106, "tr");
                __builder.OpenElement(107, "td");
                __builder.AddContent(108, row.Slot);
                __builder.CloseElement();
                __builder.OpenElement(109, "td");
                __builder.OpenElement(110, "div");
                __builder.AddAttribute(111, "style", "display:flex;align-items:center;gap:6px;");
                if (_icons.Contains(row.ItemId))
                {
                    __builder.OpenElement(112, "img");
                    __builder.AddAttribute(113, "src", "/icons/" + row.ItemId.ToString(CultureInfo.InvariantCulture) + ".png");
                    __builder.AddAttribute(114, "class", "ico");
                    __builder.AddAttribute(115, "alt");
                    __builder.CloseElement();
                }
                __builder.OpenElement(116, "span");
                __builder.AddAttribute(117, "class", "iname");
                __builder.AddContent(118, Names.Get(row.ItemId) ?? ("#" + row.ItemId.ToString(CultureInfo.InvariantCulture)));
                __builder.CloseElement();
                __builder.OpenElement(119, "span");
                __builder.AddAttribute(120, "class", "ikind");
                __builder.AddContent(121, row.ItemId);
                __builder.AddMarkupContent(122, " · ");
                __builder.AddContent(123, ItemKind.Label(row.Type));
                __builder.CloseElement();
                __builder.CloseElement();
                __builder.CloseElement();
                __builder.OpenElement(124, "td");
                __builder.AddContent(125, AdminBoxItems.LevelLabel(row.ItemId, row.Level));
                __builder.CloseElement();
                __builder.OpenElement(126, "td");
                __builder.OpenElement(127, "input");
                __builder.AddAttribute(128, "type", "number");
                __builder.AddAttribute(129, "style", "width:70px;");
                __builder.AddAttribute(130, "value", BindConverter.FormatValue(LevelEdit(row.Id, row.Level), CultureInfo.InvariantCulture));
                __builder.AddAttribute(131, "onchange", EventCallback.Factory.CreateBinder(this, delegate (int __value)
                {
                    SetLevelEdit(row.Id, __value);
                }, LevelEdit(row.Id, row.Level), CultureInfo.InvariantCulture));
                __builder.SetUpdatesAttributeName("value");
                __builder.CloseElement();
                __builder.AddMarkupContent(132, " ");
                __builder.OpenElement(133, "button");
                __builder.AddAttribute(134, "class", "sec");
                __builder.AddAttribute(135, "onclick", EventCallback.Factory.Create<MouseEventArgs>(this, (Func<Task>)delegate
                {
                    return SaveLevel(row.Id, row.ItemId);
                }));
                __builder.AddContent(136, L.T("Guardar", "Save"));
                __builder.CloseElement();
                __builder.CloseElement();
                __builder.OpenElement(137, "td");
                __builder.OpenElement(138, "button");
                __builder.AddAttribute(139, "class", "x");
                __builder.AddAttribute(140, "onclick", EventCallback.Factory.Create<MouseEventArgs>(this, (Func<Task>)delegate
                {
                    return RemoveItem(row.Id);
                }));
                __builder.AddMarkupContent(141, "×");
                __builder.CloseElement();
                __builder.CloseElement();
                __builder.CloseElement();
            }
            __builder.CloseElement();
            __builder.CloseElement();
        }
        __builder.CloseElement();
        // ---------- ADD ----------
        __builder.AddMarkupContent(142, "\r\n");
        __builder.OpenElement(143, "div");
        __builder.AddAttribute(144, "class", "row");
        __builder.OpenElement(145, "div");
        __builder.OpenElement(146, "label");
        __builder.AddContent(147, L.T("Agregar por ID", "Add by ID"));
        __builder.CloseElement();
        __builder.OpenElement(148, "input");
        __builder.AddAttribute(149, "type", "number");
        __builder.AddAttribute(150, "style", "width:120px;");
        __builder.AddAttribute(151, "value", BindConverter.FormatValue(_addId, CultureInfo.InvariantCulture));
        __builder.AddAttribute(152, "onchange", EventCallback.Factory.CreateBinder(this, delegate (int __value)
        {
            _addId = __value;
        }, _addId, CultureInfo.InvariantCulture));
        __builder.SetUpdatesAttributeName("value");
        __builder.CloseElement();
        __builder.CloseElement();
        __builder.AddMarkupContent(153, " ");
        __builder.OpenElement(154, "button");
        __builder.AddAttribute(155, "onclick", EventCallback.Factory.Create<MouseEventArgs>(this, (Func<Task>)AddById));
        __builder.AddContent(156, "+ ");
        __builder.AddContent(157, L.T("agregar", "add"));
        __builder.CloseElement();
        __builder.CloseElement();
    }
}
