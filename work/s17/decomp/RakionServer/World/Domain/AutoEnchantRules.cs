using RakionServer.World.Database;

namespace RakionServer.World.Domain;

public static class AutoEnchantRules
{
	public const int GearLevel = 15;

	public const int CellLevel = 99;

	public const int LastSlot = 16;

	public static int Apply(bool active, int slot, ItemDef? definition, int level)
	{
		if (!active || definition == null || definition.MaxEnchant == 0 || slot < 0 || slot > 16)
		{
			return level;
		}
		int num = ((slot >= 14) ? 99 : 15);
		if (level >= num)
		{
			return level;
		}
		return num;
	}
}
