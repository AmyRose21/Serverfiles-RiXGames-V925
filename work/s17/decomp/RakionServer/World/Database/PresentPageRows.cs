namespace RakionServer.World.Database;

public sealed record PresentPageRows(PresentPageRow[] Rows, byte Page, byte LastPage, int Total);
