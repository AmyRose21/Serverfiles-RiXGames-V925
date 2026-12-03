using System.Runtime.CompilerServices;
using System.Text;

namespace RakionServer.World.Domain;

public readonly record struct TimedEffects(uint NoLevelLimit, uint AutoEnchant, uint BonusPack, uint ExpPack, uint CreatureExpPack, uint ItemRental)
{
	public uint this[TimedEffect effect] => effect switch
	{
		TimedEffect.NoLevelLimit => NoLevelLimit, 
		TimedEffect.AutoEnchant => AutoEnchant, 
		TimedEffect.BonusPack => BonusPack, 
		TimedEffect.ExpPack => ExpPack, 
		TimedEffect.CreatureExpPack => CreatureExpPack, 
		_ => ItemRental, 
	};

	public TimedEffects With(TimedEffect effect, uint expiry)
	{
		return effect switch
		{
			TimedEffect.NoLevelLimit => this with
			{
				NoLevelLimit = expiry
			}, 
			TimedEffect.AutoEnchant => this with
			{
				AutoEnchant = expiry
			}, 
			TimedEffect.BonusPack => this with
			{
				BonusPack = expiry
			}, 
			TimedEffect.ExpPack => this with
			{
				ExpPack = expiry
			}, 
			TimedEffect.CreatureExpPack => this with
			{
				CreatureExpPack = expiry
			}, 
			_ => this with
			{
				ItemRental = expiry
			}, 
		};
	}

	public bool IsActive(TimedEffect effect, long nowMarker)
	{
		return this[effect] > nowMarker;
	}

	[CompilerGenerated]
	private bool PrintMembers(StringBuilder builder)
	{
		builder.Append("NoLevelLimit = ");
		builder.Append(NoLevelLimit.ToString());
		builder.Append(", AutoEnchant = ");
		builder.Append(AutoEnchant.ToString());
		builder.Append(", BonusPack = ");
		builder.Append(BonusPack.ToString());
		builder.Append(", ExpPack = ");
		builder.Append(ExpPack.ToString());
		builder.Append(", CreatureExpPack = ");
		builder.Append(CreatureExpPack.ToString());
		builder.Append(", ItemRental = ");
		builder.Append(ItemRental.ToString());
		return true;
	}
}
