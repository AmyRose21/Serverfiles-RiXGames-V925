using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class GmOperationPolicy
{
	public const byte RequiredSubStatus = 52;

	public const byte WrongSubStatusReason = 185;

	public const byte IpDeniedReason = 186;

	public static byte? DisconnectReason(byte subStatus, string remoteIp, IReadOnlySet<string> allowedIps)
	{
		if (subStatus != 52)
		{
			return 185;
		}
		if (!allowedIps.Contains(remoteIp))
		{
			return 186;
		}
		return null;
	}
}
