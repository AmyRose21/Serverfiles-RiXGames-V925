namespace RakionServer.World.Domain;

public readonly record struct StageBuffIcons(bool ExtraItem, bool EquippedItem, bool Cafe, bool ExpEvent)
{
	public static StageBuffIcons From(StageJewelryBonus.Percent jewelry, StageJewelryBonus.Percent pack, double powerUserExp, double powerUserGold, bool creatureCombo = false)
	{
		return new StageBuffIcons(pack.Exp > 0 || pack.Gold > 0 || powerUserExp > 1.0 || powerUserGold > 1.0, jewelry.Exp > 0 || jewelry.Gold > 0, Cafe: false, creatureCombo);
	}
}
