namespace RakionServer.World.Network;

public readonly record struct PresentAccept925Entry(byte Row, byte Flag, Shop925Writer.StorageRecord? Record = null);
