namespace RakionServer.World.Domain;

public readonly record struct MatchLifecycleTransition(MatchLifecycleEvent Event, byte Reason = 0);
