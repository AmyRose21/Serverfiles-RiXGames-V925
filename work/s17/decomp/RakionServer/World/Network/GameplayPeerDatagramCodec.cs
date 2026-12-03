using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public static class GameplayPeerDatagramCodec
{
	public const uint ChristmasDestroyEventId = 26279965u;

	public const uint ChristmasNoticeEventId = 26279967u;

	public const uint ChristmasSettingEventId = 26279968u;

	public const uint EventItemSettingEventId = 26279969u;

	public const uint GetEventItemEventId = 26279970u;

	public const uint DestroyEventItemEventId = 26279971u;

	public const uint SpawnChristmasBoxEventId = 1387462656u;

	public const uint ChristmasBoxItemTouchEventId = 1387462657u;

	public const uint ChristmasBoxReceiveEventId = 1387462658u;

	public const uint SpawnEventItemEventId = 1387593728u;

	public const ushort ApplicationReliablePushType = 772;

	public const ushort ApplicationReliableAckType = 773;

	public const ushort AddressUpdateType = 793;

	public const ushort TransportAckType = 16384;

	public const ushort GeneralNpcCreateType = 33543;

	public const ushort MasterGolemCreateType = 33544;

	public const ushort MapNpcCreateType = 33545;

	public const ushort EntityStateType = 33547;

	public const ushort EntityEventType = 33548;

	public const ushort MapNpcActionType = 33552;

	public const ushort MapItemSnapshotType = 33554;

	public const ushort BadPingType = 33555;

	public const ushort GameplayTickType = 33557;

	public const uint PlayerDamageEventId = 26279947u;

	public const uint PlayerRemainHpEventId = 26279948u;

	public const uint PlayerDeathEventId = 26279958u;

	public const uint RespawnEventId = 26279959u;

	public const uint SetWeaponEventId = 26279942u;

	public const uint ShootWeaponEventId = 26279943u;

	public const uint ShootShurikenEventId = 26279944u;

	public const uint RequestHoldAttackEventId = 26279945u;

	public const uint HoldAttackEventId = 26279946u;

	public const uint UsePotionEventId = 26279973u;

	public static bool TryParseChristmasSetting(ReadOnlySpan<byte> packet, out GameplayChristmasSettingEvent value)
	{
		return TryParseSetting(packet, 26279968u, out value);
	}

	public static bool TryParseEventItemSetting(ReadOnlySpan<byte> packet, out GameplayChristmasSettingEvent value)
	{
		return TryParseSetting(packet, 26279969u, out value);
	}

	public static bool TryParseChristmasNotice(ReadOnlySpan<byte> packet, out GameplayChristmasNoticeEvent value)
	{
		value = default(GameplayChristmasNoticeEvent);
		if (!TryParseExpectedEvent(packet, 26279967u, 4, out var envelope))
		{
			return false;
		}
		value = new GameplayChristmasNoticeEvent(envelope, BinaryPrimitives.ReadInt32LittleEndian(packet.Slice(19, packet.Length - 19)));
		return true;
	}

	public static bool TryParseGetEventItem(ReadOnlySpan<byte> packet, out GameplayEventItemCollectEvent value)
	{
		value = default(GameplayEventItemCollectEvent);
		if (!TryParseExpectedEvent(packet, 26279970u, 8, out var envelope))
		{
			return false;
		}
		GameplayEntityEvent envelope2 = envelope;
		ref ReadOnlySpan<byte> reference = ref packet;
		int collectorId = BinaryPrimitives.ReadInt32LittleEndian(reference.Slice(19, reference.Length - 19));
		reference = ref packet;
		value = new GameplayEventItemCollectEvent(envelope2, collectorId, BinaryPrimitives.ReadInt32LittleEndian(reference.Slice(23, reference.Length - 23)));
		return true;
	}

	public static bool TryParseDestroyEventItem(ReadOnlySpan<byte> packet, out GameplayEntityReferenceEvent value)
	{
		value = default(GameplayEntityReferenceEvent);
		if (!TryParseExpectedEvent(packet, 26279971u, 4, out var envelope))
		{
			return false;
		}
		value = new GameplayEntityReferenceEvent(envelope, BinaryPrimitives.ReadInt32LittleEndian(packet.Slice(19, packet.Length - 19)));
		return true;
	}

	public static bool TryParseSpawnChristmasBox(ReadOnlySpan<byte> packet, out GameplaySpawnChristmasBoxEvent value)
	{
		value = default(GameplaySpawnChristmasBoxEvent);
		if (!TryParseExpectedEvent(packet, 1387462656u, 20, out var envelope))
		{
			return false;
		}
		GameplayEntityEvent envelope2 = envelope;
		ref ReadOnlySpan<byte> reference = ref packet;
		GameplayVector3 position = ReadVector3(reference.Slice(19, reference.Length - 19));
		byte kind = packet[31];
		reference = ref packet;
		value = new GameplaySpawnChristmasBoxEvent(envelope2, position, kind, BinaryPrimitives.ReadInt32LittleEndian(reference.Slice(35, reference.Length - 35)));
		return true;
	}

	public static bool TryParseChristmasBoxItemTouch(ReadOnlySpan<byte> packet, out GameplayChristmasBoxActorEvent value)
	{
		return TryParseChristmasBoxActor(packet, 1387462657u, out value);
	}

	public static bool TryParseChristmasBoxReceive(ReadOnlySpan<byte> packet, out GameplayChristmasBoxActorEvent value)
	{
		return TryParseChristmasBoxActor(packet, 1387462658u, out value);
	}

	public static bool TryParseSpawnEventItem(ReadOnlySpan<byte> packet, out GameplaySpawnEventItemEvent value)
	{
		value = default(GameplaySpawnEventItemEvent);
		if (!TryParseExpectedEvent(packet, 1387593728u, 12, out var envelope))
		{
			return false;
		}
		GameplayEntityEvent envelope2 = envelope;
		ref ReadOnlySpan<byte> reference = ref packet;
		int entityId = BinaryPrimitives.ReadInt32LittleEndian(reference.Slice(19, reference.Length - 19));
		reference = ref packet;
		value = new GameplaySpawnEventItemEvent(envelope2, entityId, BinaryPrimitives.ReadInt32LittleEndian(reference.Slice(23, reference.Length - 23)), packet[27], packet[28]);
		return true;
	}

	private static bool TryParseSetting(ReadOnlySpan<byte> packet, uint eventId, out GameplayChristmasSettingEvent value)
	{
		value = default(GameplayChristmasSettingEvent);
		if (!TryParseExpectedEvent(packet, eventId, 16, out var envelope))
		{
			return false;
		}
		value = new GameplayChristmasSettingEvent(envelope, packet[19], ReadVector3(packet.Slice(23, packet.Length - 23)));
		return true;
	}

	private static bool TryParseChristmasBoxActor(ReadOnlySpan<byte> packet, uint eventId, out GameplayChristmasBoxActorEvent value)
	{
		value = default(GameplayChristmasBoxActorEvent);
		if (!TryParseExpectedEvent(packet, eventId, 4, out var envelope))
		{
			return false;
		}
		value = new GameplayChristmasBoxActorEvent(envelope, packet[19]);
		return true;
	}

	private static bool IsValidKnownChristmasEvent(ReadOnlySpan<byte> packet, GameplayEntityEvent envelope)
	{
		GameplayChristmasNoticeEvent value;
		GameplayChristmasSettingEvent value2;
		GameplayEventItemCollectEvent value3;
		GameplayEntityReferenceEvent value4;
		GameplaySpawnChristmasBoxEvent value5;
		GameplayChristmasBoxActorEvent value6;
		GameplaySpawnEventItemEvent value7;
		return envelope.EventId switch
		{
			26279965u => envelope.PayloadLength == 0, 
			26279967u => TryParseChristmasNotice(packet, out value), 
			26279968u => TryParseChristmasSetting(packet, out value2), 
			26279969u => TryParseEventItemSetting(packet, out value2), 
			26279970u => TryParseGetEventItem(packet, out value3), 
			26279971u => TryParseDestroyEventItem(packet, out value4), 
			1387462656u => TryParseSpawnChristmasBox(packet, out value5), 
			1387462657u => TryParseChristmasBoxItemTouch(packet, out value6), 
			1387462658u => TryParseChristmasBoxReceive(packet, out value6), 
			1387593728u => TryParseSpawnEventItem(packet, out value7), 
			_ => true, 
		};
	}

	public static bool TryParseNpcCreation(ReadOnlySpan<byte> packet, out GameplayNpcCreation value)
	{
		value = default(GameplayNpcCreation);
		if (packet.Length < 35)
		{
			return false;
		}
		GameplayNpcCreationKind? gameplayNpcCreationKind = CreationKind(BinaryPrimitives.ReadUInt16LittleEndian(packet));
		if (!gameplayNpcCreationKind.HasValue)
		{
			return false;
		}
		GameplayNpcCreationKind value2 = gameplayNpcCreationKind.Value;
		ref ReadOnlySpan<byte> reference = ref packet;
		uint sequence = BinaryPrimitives.ReadUInt32LittleEndian(reference.Slice(2, reference.Length - 2));
		byte sourceSeat = packet[6];
		byte ownerOrHostSeat = packet[7];
		byte npcOrTeamIndex = packet[8];
		reference = ref packet;
		ushort entityField = BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(9, reference.Length - 9));
		reference = ref packet;
		value = new GameplayNpcCreation(value2, sequence, sourceSeat, ownerOrHostSeat, npcOrTeamIndex, entityField, ReadPlacement(reference.Slice(11, reference.Length - 11)), 35, packet.Length - 35);
		return true;
	}

	public static bool TryParseEntityState(ReadOnlySpan<byte> packet, out GameplayEntityState value)
	{
		value = default(GameplayEntityState);
		bool flag = packet.Length != 20 || BinaryPrimitives.ReadUInt16LittleEndian(packet) != 33547;
		if (!flag)
		{
			byte b = packet[9];
			bool flag2 = (uint)(b - 2) <= 2u;
			flag = !flag2;
		}
		if (flag)
		{
			return false;
		}
		ref ReadOnlySpan<byte> reference = ref packet;
		uint sequence = BinaryPrimitives.ReadUInt32LittleEndian(reference.Slice(2, reference.Length - 2));
		byte sourceSeat = packet[6];
		reference = ref packet;
		ushort timingOrState = BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(7, reference.Length - 7));
		byte entityKind = packet[9];
		byte group = packet[10];
		byte index = packet[11];
		reference = ref packet;
		short x = BinaryPrimitives.ReadInt16LittleEndian(reference.Slice(12, reference.Length - 12));
		reference = ref packet;
		short y = BinaryPrimitives.ReadInt16LittleEndian(reference.Slice(14, reference.Length - 14));
		reference = ref packet;
		short z = BinaryPrimitives.ReadInt16LittleEndian(reference.Slice(16, reference.Length - 16));
		reference = ref packet;
		value = new GameplayEntityState(sequence, sourceSeat, timingOrState, entityKind, group, index, x, y, z, BinaryPrimitives.ReadInt16LittleEndian(reference.Slice(18, reference.Length - 18)));
		return true;
	}

	public static bool TryParseMapItemSnapshot(ReadOnlySpan<byte> packet, out GameplayMapItemSnapshot value)
	{
		value = default(GameplayMapItemSnapshot);
		if (packet.Length < 8 || BinaryPrimitives.ReadUInt16LittleEndian(packet) != 33554 || !IsValidMapItemSnapshot(packet))
		{
			return false;
		}
		int num = packet[7];
		GameplayMapItemState[] array = new GameplayMapItemState[num];
		for (int i = 0; i < num; i++)
		{
			array[i] = new GameplayMapItemState(packet[8 + i * 2], packet[9 + i * 2]);
		}
		value = new GameplayMapItemSnapshot(BinaryPrimitives.ReadUInt32LittleEndian(packet.Slice(2, packet.Length - 2)), packet[6], array);
		return true;
	}

	public static bool TryParseMapNpcCreateRequest(ReadOnlySpan<byte> packet, out GameplayMapNpcCreateRequest value)
	{
		value = default(GameplayMapNpcCreateRequest);
		if (packet.Length != 10 || BinaryPrimitives.ReadUInt16LittleEndian(packet) != 33552 || packet[8] != 3)
		{
			return false;
		}
		value = new GameplayMapNpcCreateRequest(BinaryPrimitives.ReadUInt32LittleEndian(packet.Slice(2, packet.Length - 2)), packet[6], packet[7], packet[8], packet[9]);
		return true;
	}

	private static GameplayNpcCreationKind? CreationKind(ushort type)
	{
		return type switch
		{
			33543 => GameplayNpcCreationKind.General, 
			33544 => GameplayNpcCreationKind.MasterGolem, 
			33545 => GameplayNpcCreationKind.Map, 
			_ => null, 
		};
	}

	private static GameplayEntityPlacement ReadPlacement(ReadOnlySpan<byte> value)
	{
		float x = ReadSingleLittleEndian(value);
		ref ReadOnlySpan<byte> reference = ref value;
		float y = ReadSingleLittleEndian(reference.Slice(4, reference.Length - 4));
		reference = ref value;
		float z = ReadSingleLittleEndian(reference.Slice(8, reference.Length - 8));
		reference = ref value;
		float heading = ReadSingleLittleEndian(reference.Slice(12, reference.Length - 12));
		reference = ref value;
		float pitch = ReadSingleLittleEndian(reference.Slice(16, reference.Length - 16));
		reference = ref value;
		return new GameplayEntityPlacement(x, y, z, heading, pitch, ReadSingleLittleEndian(reference.Slice(20, reference.Length - 20)));
	}

	public static bool TryParse(ReadOnlySpan<byte> packet, out GameplayPeerDatagram value)
	{
		value = default(GameplayPeerDatagram);
		if (packet.Length < 6)
		{
			return false;
		}
		ushort num = BinaryPrimitives.ReadUInt16LittleEndian(packet);
		if (!TryClassify(num, packet, out var kind))
		{
			return false;
		}
		if (num == 33548 && !TryParseValidEntityEvent(packet))
		{
			return false;
		}
		value = new GameplayPeerDatagram(kind, num, BinaryPrimitives.ReadUInt32LittleEndian(packet.Slice(2, packet.Length - 2)), packet[6]);
		return true;
	}

	public static bool SourceMatches(GameplayPeerDatagram datagram, byte authenticatedSeat)
	{
		bool flag = datagram.SourceSeat == authenticatedSeat;
		if (!flag)
		{
			ushort type = datagram.Type;
			bool flag2 = (uint)(type - 772) <= 1u;
			flag = flag2 && datagram.SourceSeat == byte.MaxValue;
		}
		return flag;
	}

	public static bool SourceMatches(GameplayPeerDatagram datagram, byte authenticatedSeat, ReadOnlySpan<byte> packet)
	{
		if (!SourceMatches(datagram, authenticatedSeat))
		{
			return false;
		}
		if (datagram.Type == 33548 && TryParseEntityEvent(packet, out var value))
		{
			return value.SenderSeat == authenticatedSeat;
		}
		if (datagram.Type == 33552 && TryParseMapNpcCreateRequest(packet, out var value2))
		{
			return value2.TargetSeat == authenticatedSeat;
		}
		return true;
	}

	public static bool TryParseEntityEvent(ReadOnlySpan<byte> packet, out GameplayEntityEvent value)
	{
		value = default(GameplayEntityEvent);
		if (packet.Length < 19 || BinaryPrimitives.ReadUInt16LittleEndian(packet) != 33548)
		{
			return false;
		}
		byte b = packet[8];
		if (((uint)(b - 1) > 3u && (uint)(b - 6) > 1u) || 1 == 0)
		{
			return false;
		}
		ref ReadOnlySpan<byte> reference = ref packet;
		uint num = BinaryPrimitives.ReadUInt32LittleEndian(reference.Slice(15, reference.Length - 15));
		if (num > int.MaxValue || packet.Length != (int)(19 + num))
		{
			return false;
		}
		reference = ref packet;
		uint sequence = BinaryPrimitives.ReadUInt32LittleEndian(reference.Slice(2, reference.Length - 2));
		byte transportSourceSeat = packet[6];
		byte senderSeat = packet[7];
		byte primaryEntitySeat = packet[9];
		byte secondaryEntitySeat = packet[10];
		reference = ref packet;
		value = new GameplayEntityEvent(sequence, transportSourceSeat, senderSeat, b, primaryEntitySeat, secondaryEntitySeat, BinaryPrimitives.ReadUInt32LittleEndian(reference.Slice(11, reference.Length - 11)), (int)num);
		return true;
	}

	public static bool TryParsePlayerVitals(ReadOnlySpan<byte> packet, out GameplayPlayerVitals value)
	{
		value = default(GameplayPlayerVitals);
		if (!TryParseEntityEvent(packet, out var value2) || value2.EventId != 26279948 || value2.PayloadLength != 12)
		{
			return false;
		}
		GameplayEntityEvent envelope = value2;
		ref ReadOnlySpan<byte> reference = ref packet;
		uint playerId = BinaryPrimitives.ReadUInt32LittleEndian(reference.Slice(19, reference.Length - 19));
		reference = ref packet;
		float hp = ReadSingleLittleEndian(reference.Slice(23, reference.Length - 23));
		reference = ref packet;
		value = new GameplayPlayerVitals(envelope, playerId, hp, ReadSingleLittleEndian(reference.Slice(27, reference.Length - 27)));
		return true;
	}

	public static bool TryParsePlayerDamage(ReadOnlySpan<byte> packet, out GameplayPlayerDamage value)
	{
		value = default(GameplayPlayerDamage);
		if (!TryParseExpectedEvent(packet, 26279947u, 40, out var envelope))
		{
			return false;
		}
		GameplayEntityEvent envelope2 = envelope;
		ref ReadOnlySpan<byte> reference = ref packet;
		uint playerId = BinaryPrimitives.ReadUInt32LittleEndian(reference.Slice(19, reference.Length - 19));
		byte damageType = packet[23];
		byte damageMotionType = packet[24];
		reference = ref packet;
		ushort reserved = BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(25, reference.Length - 25));
		reference = ref packet;
		float firstDamageValue = ReadSingleLittleEndian(reference.Slice(27, reference.Length - 27));
		reference = ref packet;
		float secondDamageValue = ReadSingleLittleEndian(reference.Slice(31, reference.Length - 31));
		reference = ref packet;
		GameplayVector3 firstVector = ReadVector3(reference.Slice(35, reference.Length - 35));
		reference = ref packet;
		value = new GameplayPlayerDamage(envelope2, playerId, damageType, damageMotionType, reserved, firstDamageValue, secondDamageValue, firstVector, ReadVector3(reference.Slice(47, reference.Length - 47)));
		return true;
	}

	public static bool TryParsePlayerDeath(ReadOnlySpan<byte> packet, out GameplayPlayerDeath value)
	{
		value = default(GameplayPlayerDeath);
		if (!TryParseExpectedEvent(packet, 26279958u, 12, out var envelope))
		{
			return false;
		}
		value = new GameplayPlayerDeath(envelope, ReadVector3(packet.Slice(19, packet.Length - 19)));
		return true;
	}

	public static bool TryParseUsePotion(ReadOnlySpan<byte> packet, out GameplayUsePotionEvent value)
	{
		value = default(GameplayUsePotionEvent);
		if (!TryParseExpectedEvent(packet, 26279973u, 8, out var envelope))
		{
			return false;
		}
		ref ReadOnlySpan<byte> reference = ref packet;
		int num = BinaryPrimitives.ReadInt32LittleEndian(reference.Slice(19, reference.Length - 19));
		if ((num < 0 || num > 7) ? true : false)
		{
			return false;
		}
		GameplayEntityEvent envelope2 = envelope;
		reference = ref packet;
		value = new GameplayUsePotionEvent(envelope2, num, BinaryPrimitives.ReadInt32LittleEndian(reference.Slice(23, reference.Length - 23)));
		return true;
	}

	public static bool TryParseSetWeapon(ReadOnlySpan<byte> packet, out GameplaySetWeaponEvent value)
	{
		value = default(GameplaySetWeaponEvent);
		if (!TryParseExpectedEvent(packet, 26279942u, 8, out var envelope))
		{
			return false;
		}
		GameplayEntityEvent envelope2 = envelope;
		ref ReadOnlySpan<byte> reference = ref packet;
		int weaponSelector = BinaryPrimitives.ReadInt32LittleEndian(reference.Slice(19, reference.Length - 19));
		reference = ref packet;
		value = new GameplaySetWeaponEvent(envelope2, weaponSelector, BinaryPrimitives.ReadInt32LittleEndian(reference.Slice(23, reference.Length - 23)));
		return true;
	}

	public static bool TryParseShootWeapon(ReadOnlySpan<byte> packet, out GameplayShootWeaponEvent value)
	{
		value = default(GameplayShootWeaponEvent);
		if (!TryParseExpectedEvent(packet, 26279943u, 28, out var envelope))
		{
			return false;
		}
		GameplayEntityEvent envelope2 = envelope;
		ref ReadOnlySpan<byte> reference = ref packet;
		GameplayVector3 firstVector = ReadVector3(reference.Slice(19, reference.Length - 19));
		reference = ref packet;
		value = new GameplayShootWeaponEvent(envelope2, firstVector, ReadVector3(reference.Slice(31, reference.Length - 31)), packet[43], packet[44], packet[45], packet[46]);
		return true;
	}

	public static bool TryParseShootShuriken(ReadOnlySpan<byte> packet, out GameplayShootShurikenEvent value)
	{
		value = default(GameplayShootShurikenEvent);
		if (!TryParseExpectedEvent(packet, 26279944u, 28, out var envelope))
		{
			return false;
		}
		GameplayEntityEvent envelope2 = envelope;
		ref ReadOnlySpan<byte> reference = ref packet;
		GameplayVector3 firstVector = ReadVector3(reference.Slice(19, reference.Length - 19));
		reference = ref packet;
		GameplayVector3 secondVector = ReadVector3(reference.Slice(31, reference.Length - 31));
		byte projectileCount = packet[43];
		byte variant = packet[44];
		reference = ref packet;
		value = new GameplayShootShurikenEvent(envelope2, firstVector, secondVector, projectileCount, variant, BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(45, reference.Length - 45)));
		return true;
	}

	public static bool TryParseRequestHoldAttack(ReadOnlySpan<byte> packet, out GameplayRequestHoldAttackEvent value)
	{
		value = default(GameplayRequestHoldAttackEvent);
		if (!TryParseExpectedEvent(packet, 26279945u, 16, out var envelope))
		{
			return false;
		}
		GameplayEntityEvent envelope2 = envelope;
		ref ReadOnlySpan<byte> reference = ref packet;
		uint entityWord = BinaryPrimitives.ReadUInt32LittleEndian(reference.Slice(19, reference.Length - 19));
		byte entityIndex = packet[23];
		byte entitySubIndex = packet[24];
		reference = ref packet;
		ushort reserved = BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(25, reference.Length - 25));
		reference = ref packet;
		float maximumDistance = ReadSingleLittleEndian(reference.Slice(27, reference.Length - 27));
		reference = ref packet;
		value = new GameplayRequestHoldAttackEvent(envelope2, entityWord, entityIndex, entitySubIndex, reserved, maximumDistance, BinaryPrimitives.ReadUInt32LittleEndian(reference.Slice(31, reference.Length - 31)));
		return true;
	}

	public static bool TryParseHoldAttack(ReadOnlySpan<byte> packet, out GameplayHoldAttackEvent value)
	{
		value = default(GameplayHoldAttackEvent);
		if (!TryParseExpectedEvent(packet, 26279946u, 16, out var envelope))
		{
			return false;
		}
		GameplayEntityEvent envelope2 = envelope;
		ref ReadOnlySpan<byte> reference = ref packet;
		uint entityWord = BinaryPrimitives.ReadUInt32LittleEndian(reference.Slice(19, reference.Length - 19));
		byte entityIndex = packet[23];
		byte entitySubIndex = packet[24];
		reference = ref packet;
		ushort reserved = BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(25, reference.Length - 25));
		reference = ref packet;
		uint argument = BinaryPrimitives.ReadUInt32LittleEndian(reference.Slice(27, reference.Length - 27));
		byte actorIndex = packet[31];
		byte actorSubIndex = packet[32];
		reference = ref packet;
		value = new GameplayHoldAttackEvent(envelope2, entityWord, entityIndex, entitySubIndex, reserved, argument, actorIndex, actorSubIndex, BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(33, reference.Length - 33)));
		return true;
	}

	private static bool TryParseExpectedEvent(ReadOnlySpan<byte> packet, uint eventId, int payloadLength, out GameplayEntityEvent envelope)
	{
		if (TryParseEntityEvent(packet, out envelope) && envelope.EventId == eventId)
		{
			return envelope.PayloadLength == payloadLength;
		}
		return false;
	}

	private static bool TryParseValidEntityEvent(ReadOnlySpan<byte> packet)
	{
		if (!TryParseEntityEvent(packet, out var value))
		{
			return false;
		}
		if (value.EventId == 26279973 && !TryParseUsePotion(packet, out var _))
		{
			return false;
		}
		return IsValidKnownChristmasEvent(packet, value);
	}

	private static GameplayVector3 ReadVector3(ReadOnlySpan<byte> value)
	{
		float x = ReadSingleLittleEndian(value);
		ref ReadOnlySpan<byte> reference = ref value;
		float y = ReadSingleLittleEndian(reference.Slice(4, reference.Length - 4));
		reference = ref value;
		return new GameplayVector3(x, y, ReadSingleLittleEndian(reference.Slice(8, reference.Length - 8)));
	}

	private static float ReadSingleLittleEndian(ReadOnlySpan<byte> value)
	{
		return BitConverter.Int32BitsToSingle(BinaryPrimitives.ReadInt32LittleEndian(value));
	}

	public static bool TryParseBadPing(ReadOnlySpan<byte> packet, out GameplayBadPingStatus value)
	{
		value = default(GameplayBadPingStatus);
		if (packet.Length != 9 || BinaryPrimitives.ReadUInt16LittleEndian(packet) != 33555 || packet[8] > 1)
		{
			return false;
		}
		value = new GameplayBadPingStatus(BinaryPrimitives.ReadUInt32LittleEndian(packet.Slice(2, packet.Length - 2)), packet[6], packet[7], packet[8] != 0);
		return true;
	}

	private static bool TryClassify(ushort type, ReadOnlySpan<byte> packet, out GameplayPeerDatagramKind kind)
	{
		GameplayPeerDatagramKind gameplayPeerDatagramKind;
		switch (type)
		{
		case 772:
			gameplayPeerDatagramKind = GameplayPeerDatagramKind.ApplicationReliablePush;
			break;
		case 773:
			gameplayPeerDatagramKind = GameplayPeerDatagramKind.ApplicationReliableAck;
			break;
		case 793:
			gameplayPeerDatagramKind = GameplayPeerDatagramKind.AddressUpdate;
			break;
		case 16384:
			gameplayPeerDatagramKind = GameplayPeerDatagramKind.TransportAck;
			break;
		case 33555:
			gameplayPeerDatagramKind = GameplayPeerDatagramKind.BadPingStatus;
			break;
		case 33543:
		case 33544:
		case 33545:
		case 33547:
		case 33548:
		case 33552:
		case 33554:
		case 33557:
			gameplayPeerDatagramKind = GameplayPeerDatagramKind.ReliableMessage;
			break;
		default:
			gameplayPeerDatagramKind = GameplayPeerDatagramKind.ApplicationReliablePush;
			break;
		}
		kind = gameplayPeerDatagramKind;
		switch (type)
		{
		case 772:
		case 773:
		{
			int length = packet.Length;
			return (uint)(length - 12) <= 1u;
		}
		case 793:
			return packet.Length == 8;
		case 16384:
			return packet.Length == 11;
		case 33543:
		case 33544:
		case 33545:
		{
			GameplayNpcCreation value4;
			return TryParseNpcCreation(packet, out value4);
		}
		case 33547:
		{
			GameplayEntityState value3;
			return TryParseEntityState(packet, out value3);
		}
		case 33548:
			return packet.Length >= 19;
		case 33552:
		{
			GameplayMapNpcCreateRequest value2;
			return TryParseMapNpcCreateRequest(packet, out value2);
		}
		case 33554:
		{
			GameplayMapItemSnapshot value;
			return TryParseMapItemSnapshot(packet, out value);
		}
		case 33555:
			return packet.Length == 9 && packet[8] <= 1;
		case 33557:
			return packet.Length == 8;
		default:
			return false;
		}
	}

	private static bool IsValidMapItemSnapshot(ReadOnlySpan<byte> packet)
	{
		if (packet.Length < 8)
		{
			return false;
		}
		int num = packet[7];
		if (num <= 65)
		{
			return packet.Length == 8 + num * 2;
		}
		return false;
	}
}
