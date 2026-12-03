using RakionServer.Common;

namespace RakionServer.World.Network;

public sealed class HandlerContext
{
	public readonly WorldServer World;

	public readonly ClientSession User;

	public readonly ushort Opcode;

	public readonly PacketReader P;

	public readonly byte[] Raw;

	public HandlerContext(WorldServer world, ClientSession user, ushort opcode, PacketReader p, byte[] raw)
	{
		World = world;
		User = user;
		Opcode = opcode;
		P = p;
		Raw = raw;
	}
}
