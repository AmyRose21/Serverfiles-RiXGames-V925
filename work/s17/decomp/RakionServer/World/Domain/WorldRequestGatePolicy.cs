namespace RakionServer.World.Domain;

public static class WorldRequestGatePolicy
{
	private enum CharacterGate : byte
	{
		Any,
		Unselected,
		Selected
	}

	private readonly record struct Contract(CharacterGate Character, byte? Status, ushort IdentityFailure, RequestGateResult PhaseFailure);

	public static RequestGateResult Evaluate(ushort opcode, int gameInfoId, int activeCharacterId, byte status)
	{
		Contract? contract = ContractFor(opcode);
		if (!contract.HasValue)
		{
			return new RequestGateResult(RequestGateAction.Allow, 0);
		}
		Contract value = contract.Value;
		bool flag = gameInfoId > 0;
		if (flag)
		{
			flag = value.Character switch
			{
				CharacterGate.Unselected => activeCharacterId <= 0, 
				CharacterGate.Selected => activeCharacterId > 0, 
				_ => true, 
			};
		}
		if (!flag)
		{
			return new RequestGateResult(RequestGateAction.Disconnect, value.IdentityFailure);
		}
		if (value.Status.HasValue && status != value.Status.Value)
		{
			return value.PhaseFailure;
		}
		return new RequestGateResult(RequestGateAction.Allow, 0);
	}

	private static Contract? ContractFor(ushort opcode)
	{
		return opcode switch
		{
			14 => Unselected(22), 
			18 => Unselected(25), 
			19 => Unselected(28), 
			20 => Unselected(29), 
			15 => Account(26), 
			21 => Account(31), 
			25 => Account(40), 
			26 => Account(42), 
			27 => Account(43), 
			28 => Account(44), 
			44 => InPhase(2, 50, 51), 
			45 => InPhase(2, 52, 53), 
			46 => InPhase(2, 54, 55), 
			47 => InPhase(2, 57, 58), 
			49 => InPhase(2, 60, 61), 
			50 => InPhase(2, 63, 64), 
			53 => InPhase(2, 65, 66), 
			54 => InPhase(2, 70, 71), 
			56 => new Contract(CharacterGate.Selected, (byte)2, 74, new RequestGateResult(RequestGateAction.ReplyStatus, 5)), 
			57 => InPhase(2, 78, 79), 
			58 => InPhase(2, 80, 81), 
			59 => InPhase(2, 82, 83), 
			72 => InPhase(3, 129, 130), 
			74 => InPhase(3, 131, 132), 
			75 => InPhase(3, 134, 135), 
			79 => InPhase(3, 143, 144), 
			83 => InPhase(3, 152, 153), 
			107 => Selected(194), 
			108 => Selected(195), 
			109 => Selected(196), 
			111 => InPhase(2, 211, 212), 
			112 => InPhase(2, 217, 218), 
			113 => InPhase(2, 219, 220), 
			115 => InPhase(2, 222, 223), 
			_ => null, 
		};
	}

	private static Contract Account(ushort failure)
	{
		return new Contract(CharacterGate.Any, null, failure, default(RequestGateResult));
	}

	private static Contract Unselected(ushort failure)
	{
		return new Contract(CharacterGate.Unselected, null, failure, default(RequestGateResult));
	}

	private static Contract Selected(ushort failure)
	{
		return new Contract(CharacterGate.Selected, null, failure, default(RequestGateResult));
	}

	private static Contract InPhase(byte status, ushort identityFailure, ushort phaseFailure)
	{
		return new Contract(CharacterGate.Selected, status, identityFailure, new RequestGateResult(RequestGateAction.Disconnect, phaseFailure));
	}
}
