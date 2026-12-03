namespace RakionServer.World.Domain;

public readonly record struct EquipCharacter(byte Class, byte Level, byte Advance = 0, bool NoLevelLimit = false);
