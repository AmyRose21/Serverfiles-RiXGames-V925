using System;
using System.Collections.Generic;
using System.Linq;
using dnlib.DotNet;
using dnlib.DotNet.Emit;

// S15 patcher — fixes the admin panel item storage (post ILRepack merge):
//  P1. ListBoxAsync SQL: legacy `itembox` -> real `useriteminfo` (characterid=0)
//      so the panel shows the actual inventory.
//  P2. Five AccountDetail<>c lambdas: `QSlot==0` -> `Type!=13` (box grid shows
//      everything except potions), `QSlot>0` -> `Type==13` (potion row shows
//      potions only, now ordered by the real storage cell).
//  P3. AddItemBoxAsync / DeleteBoxItemAsync stubs -> call AdminBoxItems helpers
//      (write useriteminfo directly: free cell, serial 8000000+id, creature
//      level, audited through AdminDb.ExecuteAuditedBatchAsync via reflection).
//  P4. AccountDetail.BuildRenderTree: inject a link to the new level-editor
//      page /account/{Id}/items after the "Inventario del juego" header.
// Aborts without writing if ANY anchor mismatches.
internal static class Patcher
{
    private const string OldSql = "SELECT ib.id, ib.itemid, ib.qslot, IFNULL(ii.type,-1) FROM itembox ib LEFT JOIN iteminfo ii ON ii.id=ib.itemid WHERE ib.userid=@id ORDER BY ib.id";
    private const string NewSql = "SELECT ui.id, ui.itemid, ui.slot, IFNULL(ii.type,-1) FROM useriteminfo ui LEFT JOIN iteminfo ii ON ii.id=ui.itemid WHERE ui.userid=@id AND ui.characterid=0 ORDER BY ui.slot, ui.id";

    private static int Main(string[] args)
    {
        if (args.Length != 2)
        {
            Console.Error.WriteLine("usage: patchpanel <merged.dll> <out.dll>");
            return 2;
        }
        string inPath = args[0], outPath = args[1];
        ModuleDef target = ModuleDefMD.Load(inPath);

        // ---------- P1: SQL swap ----------
        int swaps = 0;
        foreach (TypeDef t in target.GetTypes())
        {
            foreach (MethodDef m in t.Methods)
            {
                if (m.Body == null) continue;
                foreach (Instruction i in m.Body.Instructions)
                {
                    if (i.OpCode == OpCodes.Ldstr && (string)i.Operand == OldSql)
                    {
                        i.Operand = NewSql;
                        swaps++;
                    }
                }
            }
        }
        if (swaps != 1)
        {
            Console.Error.WriteLine($"P1: expected 1 SQL swap, found {swaps} — aborting");
            return 1;
        }
        Console.WriteLine("P1 ok: ListBoxAsync SQL -> useriteminfo (characterid=0)");

        // ---------- P2: lambda rewrites ----------
        TypeDef acc = target.GetTypes().FirstOrDefault(t => t.Name == "AccountDetail" && t.DeclaringType == null)
            ?? throw new InvalidOperationException("AccountDetail not found");
        TypeDef boxRow = target.Types.FirstOrDefault(t => t.Name == "BoxItemRow")
            ?? throw new InvalidOperationException("BoxItemRow not found");
        MethodDef getType = boxRow.Methods.FirstOrDefault(m => m.Name == "get_Type")
            ?? throw new InvalidOperationException("BoxItemRow.get_Type not found");

        int eqRewritten = 0, gtRewritten = 0;
        foreach (TypeDef nt in acc.NestedTypes.Where(t => t.Name == "<>c"))
        {
            foreach (MethodDef m in nt.Methods)
            {
                if (m.Body == null) continue;
                var sig = m.MethodSig;
                if (sig == null || sig.RetType.FullName != "System.Boolean" || sig.Params.Count != 1) continue;
                var b = m.Body.Instructions;
                if (b.Count != 5) continue;
                if (b[0].OpCode != OpCodes.Ldarg_1 || b[1].Operand is not IMethod im || im.Name != "get_QSlot") continue;
                if (b[2].OpCode != OpCodes.Ldc_I4_0) continue;
                if (b[4].OpCode != OpCodes.Ret) continue;
                var nb = new CilBody();
                if (b[3].OpCode == OpCodes.Ceq)
                {
                    // QSlot == 0  ->  Type != 13
                    nb.Instructions.Add(new Instruction(OpCodes.Ldarg_1));
                    nb.Instructions.Add(new Instruction(OpCodes.Callvirt, getType));
                    nb.Instructions.Add(new Instruction(OpCodes.Ldc_I4_S, (sbyte)13));
                    nb.Instructions.Add(new Instruction(OpCodes.Ceq));
                    nb.Instructions.Add(new Instruction(OpCodes.Ldc_I4_0));
                    nb.Instructions.Add(new Instruction(OpCodes.Ceq));
                    nb.Instructions.Add(new Instruction(OpCodes.Ret));
                    eqRewritten++;
                }
                else if (b[3].OpCode == OpCodes.Cgt)
                {
                    // QSlot > 0  ->  Type == 13
                    nb.Instructions.Add(new Instruction(OpCodes.Ldarg_1));
                    nb.Instructions.Add(new Instruction(OpCodes.Callvirt, getType));
                    nb.Instructions.Add(new Instruction(OpCodes.Ldc_I4_S, (sbyte)13));
                    nb.Instructions.Add(new Instruction(OpCodes.Ceq));
                    nb.Instructions.Add(new Instruction(OpCodes.Ret));
                    gtRewritten++;
                }
                else
                {
                    continue;
                }
                nb.MaxStack = 3;
                nb.InitLocals = false;
                m.Body = nb;
                Console.WriteLine($"P2 ok: {m.Name} -> {(b[3].OpCode == OpCodes.Ceq ? "Type!=13" : "Type==13")}");
            }
        }
        if (eqRewritten != 3 || gtRewritten != 2)
        {
            Console.Error.WriteLine($"P2: expected 3+2 lambda rewrites, got {eqRewritten}+{gtRewritten} — aborting");
            return 1;
        }

        // ---------- P3: stub rewrites ----------
        TypeDef adminDb = target.Types.FirstOrDefault(t => t.Name == "AdminDb")
            ?? throw new InvalidOperationException("AdminDb not found");
        TypeDef boxItems = target.Types.FirstOrDefault(t => t.Name == "AdminBoxItems")
            ?? throw new InvalidOperationException("AdminBoxItems not found (merge failed?)");
        MethodDef addAsync = boxItems.Methods.FirstOrDefault(m => m.Name == "AddItemAsync" && m.MethodSig.Params.Count == 4)
            ?? throw new InvalidOperationException("AdminBoxItems.AddItemAsync not found");
        MethodDef delAsync = boxItems.Methods.FirstOrDefault(m => m.Name == "DeleteItemAsync" && m.MethodSig.Params.Count == 3)
            ?? throw new InvalidOperationException("AdminBoxItems.DeleteItemAsync not found");

        MethodDef addStub = adminDb.Methods.FirstOrDefault(m => m.Name == "AddItemBoxAsync" && m.MethodSig.Params.Count == 3)
            ?? throw new InvalidOperationException("AddItemBoxAsync not found");
        MethodDef delStub = adminDb.Methods.FirstOrDefault(m => m.Name == "DeleteBoxItemAsync" && m.MethodSig.Params.Count == 2)
            ?? throw new InvalidOperationException("DeleteBoxItemAsync not found");

        var bodyAdd = new CilBody();
        bodyAdd.Instructions.Add(new Instruction(OpCodes.Ldarg_0));
        bodyAdd.Instructions.Add(new Instruction(OpCodes.Ldarg_1));
        bodyAdd.Instructions.Add(new Instruction(OpCodes.Ldarg_2));
        bodyAdd.Instructions.Add(new Instruction(OpCodes.Ldarg_3));
        bodyAdd.Instructions.Add(new Instruction(OpCodes.Call, addAsync));
        bodyAdd.Instructions.Add(new Instruction(OpCodes.Ret));
        bodyAdd.MaxStack = 4;
        bodyAdd.InitLocals = false;
        addStub.Body = bodyAdd;

        var bodyDel = new CilBody();
        bodyDel.Instructions.Add(new Instruction(OpCodes.Ldarg_0));
        bodyDel.Instructions.Add(new Instruction(OpCodes.Ldarg_1));
        bodyDel.Instructions.Add(new Instruction(OpCodes.Ldarg_2));
        bodyDel.Instructions.Add(new Instruction(OpCodes.Call, delAsync));
        bodyDel.Instructions.Add(new Instruction(OpCodes.Ret));
        bodyDel.MaxStack = 3;
        bodyDel.InitLocals = false;
        delStub.Body = bodyDel;
        Console.WriteLine("P3 ok: AddItemBoxAsync -> AdminBoxItems.AddItemAsync, DeleteBoxItemAsync -> AdminBoxItems.DeleteItemAsync");

        // ---------- P4: render-tree link injection ----------
        MethodDef brt = acc.Methods.FirstOrDefault(m => m.Name == "BuildRenderTree")
            ?? throw new InvalidOperationException("BuildRenderTree not found");
        var ins = brt.Body.Instructions;
        int anchor = -1;
        for (int i = 0; i < ins.Count - 3; i++)
        {
            if (ins[i].OpCode == OpCodes.Ldstr && (string)ins[i].Operand == "Inventario del juego"
                && ins[i + 1].OpCode == OpCodes.Ldstr && (string)ins[i + 1].Operand == "In-game inventory"
                && ins[i + 2].OpCode == OpCodes.Callvirt && ins[i + 2].Operand is IMethod im2 && im2.Name == "T"
                && ins[i + 3].OpCode == OpCodes.Callvirt && ins[i + 3].Operand is IMethod im3 && im3.Name == "AddContent")
            {
                anchor = i + 3;
                break;
            }
        }
        if (anchor < 0)
        {
            Console.Error.WriteLine("P4: anchor 'Inventario del juego' + AddContent not found — aborting");
            return 1;
        }
        // reuse operand identities from the existing body:
        Instruction openIns = ins.FirstOrDefault(x => x.Operand is IMethod mmm && mmm.Name == "OpenElement")
            ?? throw new InvalidOperationException("OpenElement operand not reusable");
        IMethod mOpen = (IMethod)openIns.Operand;
        IMethod mAddAttrS = null;
        foreach (Instruction x in ins)
        {
            if (x.Operand is IMethod mm && mm.Name == "AddAttribute" && mm.MethodSig.Params.Count == 3
                && mm.MethodSig.Params[2].ToString() == "System.String")
            {
                mAddAttrS = mm;
                break;
            }
        }
        IMethod mAddContent = (IMethod)ins[anchor].Operand;
        IMethod mLangT = (IMethod)ins[anchor - 1].Operand; // Lang::T right before the AddContent
        Instruction closeIns = ins.FirstOrDefault(x => x.Operand is IMethod mmm && mmm.Name == "CloseElement")
            ?? throw new InvalidOperationException("CloseElement operand not reusable");
        IMethod mClose = (IMethod)closeIns.Operand;
        MethodDef getId = acc.Methods.FirstOrDefault(m => m.Name == "get_Id")
            ?? throw new InvalidOperationException("AccountDetail.get_Id not found");
        MethodDef getL = acc.Methods.FirstOrDefault(m => m.Name == "get_L")
            ?? throw new InvalidOperationException("AccountDetail.get_L not found");
        Importer importer = new Importer(target);
        IMethod concat3 = importer.Import(typeof(string).GetMethod("Concat", new[] { typeof(string), typeof(string), typeof(string) })
            ?? throw new InvalidOperationException("string.Concat not found"));
        if (mAddAttrS == null) { Console.Error.WriteLine("P4: no 3-arg AddAttribute operand to reuse — aborting"); return 1; }
        if (mLangT.Name != "T") { Console.Error.WriteLine("P4: Lang.T anchor mismatch — aborting"); return 1; }

        var link = new List<Instruction>
        {
            new Instruction(OpCodes.Ldarg_1),
            new Instruction(OpCodes.Ldc_I4, 4401),
            new Instruction(OpCodes.Ldstr, "span"),
            new Instruction(OpCodes.Callvirt, mOpen),
            new Instruction(OpCodes.Ldarg_1),
            new Instruction(OpCodes.Ldc_I4, 4402),
            new Instruction(OpCodes.Ldstr, "style"),
            new Instruction(OpCodes.Ldstr, "float:right;font-size:13px;font-weight:400;"),
            new Instruction(OpCodes.Callvirt, mAddAttrS),
            new Instruction(OpCodes.Ldarg_1),
            new Instruction(OpCodes.Ldc_I4, 4403),
            new Instruction(OpCodes.Ldstr, "a"),
            new Instruction(OpCodes.Callvirt, mOpen),
            new Instruction(OpCodes.Ldarg_1),
            new Instruction(OpCodes.Ldc_I4, 4404),
            new Instruction(OpCodes.Ldstr, "href"),
            new Instruction(OpCodes.Ldstr, "/account/"),
            new Instruction(OpCodes.Ldarg_0),
            new Instruction(OpCodes.Call, getId),
            new Instruction(OpCodes.Ldstr, "/items"),
            new Instruction(OpCodes.Call, concat3),
            new Instruction(OpCodes.Callvirt, mAddAttrS),
            new Instruction(OpCodes.Ldarg_1),
            new Instruction(OpCodes.Ldc_I4, 4405),
            new Instruction(OpCodes.Ldarg_0),
            new Instruction(OpCodes.Call, getL),
            new Instruction(OpCodes.Ldstr, "Editor de niveles →"),
            new Instruction(OpCodes.Ldstr, "Level editor →"),
            new Instruction(OpCodes.Callvirt, mLangT),
            new Instruction(OpCodes.Callvirt, mAddContent),
            new Instruction(OpCodes.Ldarg_1),
            new Instruction(OpCodes.Callvirt, mClose),
            new Instruction(OpCodes.Ldarg_1),
            new Instruction(OpCodes.Callvirt, mClose),
        };
        for (int k = 0; k < link.Count; k++)
            ins.Insert(anchor + 1 + k, link[k]);
        Console.WriteLine($"P4 ok: editor link injected at IL idx {anchor + 1} (+{link.Count} instructions)");

        // ---------- write ----------
        target.Write(outPath);
        Console.WriteLine($"written: {outPath}");
        return 0;
    }
}
