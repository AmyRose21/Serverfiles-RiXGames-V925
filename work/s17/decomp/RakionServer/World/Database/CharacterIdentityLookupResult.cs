namespace RakionServer.World.Database;

public sealed record CharacterIdentityLookupResult(CharacterIdentityLookupStatus Status, CharacterIdentity? Identity = null);
