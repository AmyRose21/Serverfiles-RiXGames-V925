using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record EquipmentCombatBonus(int BasicAttack, int Hp, int Ap, double Freeze, double Slow, double Lifesteal, double Fear = 0.0)
{
	public static readonly EquipmentCombatBonus None = new EquipmentCombatBonus(0, 0, 0, 0.0, 0.0, 0.0);

	[CompilerGenerated]
	private EquipmentCombatBonus(EquipmentCombatBonus original)
	{
		BasicAttack = original.BasicAttack;
		Hp = original.Hp;
		Ap = original.Ap;
		Freeze = original.Freeze;
		Slow = original.Slow;
		Lifesteal = original.Lifesteal;
		Fear = original.Fear;
	}
}
