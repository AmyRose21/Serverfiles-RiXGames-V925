namespace RakionServer.World.Domain;

public readonly record struct PostStampCheck(int StampId, byte SenderLevel, byte ItemPostType, bool ItemPosted, bool RecipientFound, int UsedToday);
