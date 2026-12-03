using RakionServer.World.Network;

namespace RakionServer.World.CharSelect;

public sealed record CharacterEquipmentItem(byte Slot, ushort ItemId, byte Refinement, int Count, ushort Appearance = 0, EquipmentBridge925.RowDetail Detail = default(EquipmentBridge925.RowDetail));
