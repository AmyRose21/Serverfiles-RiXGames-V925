namespace RakionServer.World.Domain;

public static class CharacterLifecycleRules
{
	public static bool CanCreate(int gameInfoId, int activeCharacterId, byte characterClass, byte slot, byte slotCount)
	{
		if (gameInfoId > 0 && activeCharacterId == 0 && characterClass < 6 && slotCount > 0)
		{
			return slot < slotCount;
		}
		return false;
	}

	public static bool DualistBlocked(byte characterClass, int requiredLevel, int highestLevel)
	{
		if (characterClass == 5 && requiredLevel > 0)
		{
			return highestLevel < requiredLevel;
		}
		return false;
	}

	public static bool CanSelect(int gameInfoId, int activeCharacterId, int characterId)
	{
		if (gameInfoId > 0 && activeCharacterId == 0)
		{
			return characterId != 0;
		}
		return false;
	}
}
