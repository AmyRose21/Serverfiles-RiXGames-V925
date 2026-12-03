using System;
using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public sealed class EventRulesCatalog
{
	public IReadOnlyList<StageRewardDefinition> StageRewards { get; }

	public IReadOnlyList<EquipmentEffectsDefinition> EquipmentEffects { get; }

	public IReadOnlyList<SpecialDiscountDefinition> SpecialDiscounts { get; }

	public IReadOnlyList<KillCountDefinition> KillCount { get; }

	public int PopupPercentage { get; }

	public int NoticeImageCount { get; }

	public EventRulesCatalog(IReadOnlyList<StageRewardDefinition> stageRewards, IReadOnlyList<EquipmentEffectsDefinition> equipmentEffects, IReadOnlyList<SpecialDiscountDefinition> specialDiscounts, IReadOnlyList<KillCountDefinition> killCount, int popupPercentage, int noticeImageCount)
	{
		StageRewards = stageRewards ?? throw new ArgumentNullException("stageRewards");
		EquipmentEffects = equipmentEffects ?? throw new ArgumentNullException("equipmentEffects");
		SpecialDiscounts = specialDiscounts ?? throw new ArgumentNullException("specialDiscounts");
		KillCount = killCount ?? throw new ArgumentNullException("killCount");
		PopupPercentage = popupPercentage;
		NoticeImageCount = noticeImageCount;
		Validate();
	}

	private void Validate()
	{
		if (StageRewards.Count == 0 || EquipmentEffects.Count == 0 || KillCount.Count == 0 || PopupPercentage < 0 || PopupPercentage > 100 || NoticeImageCount < 0 || StageRewards.Any((StageRewardDefinition rule) => rule.MapId <= 0 || rule.ItemIds.Count == 0 || rule.ItemIds.Any((int id) => id <= 0)) || (from rule in StageRewards
			group rule by rule.MapId).Any((IGrouping<int, StageRewardDefinition> group) => group.Count() != 1) || EquipmentEffects.Any((EquipmentEffectsDefinition rule) => rule.ItemId <= 0 || rule.Effects.Count != 3 || rule.Effects.Any((EquipmentEffectDefinition effect) => effect.EffectType < 0 || effect.Terms < 0 || effect.Target < 0 || effect.TimeMs < 0 || effect.Chance < 0 || effect.Chance > 100 || effect.DelayTimeMs < 0)) || (from rule in EquipmentEffects
			group rule by rule.ItemId).Any((IGrouping<int, EquipmentEffectsDefinition> group) => group.Count() != 1) || SpecialDiscounts.Any((SpecialDiscountDefinition rule) => rule.ItemId <= 0 || rule.BuyType < 0 || rule.Price < 0) || (from rule in SpecialDiscounts
			group rule by rule.ItemId).Any((IGrouping<int, SpecialDiscountDefinition> group) => group.Count() != 1) || KillCount.Any(delegate(KillCountDefinition rule)
		{
			bool flag = rule.Grade < 0;
			if (!flag)
			{
				int red = rule.Red;
				bool flag2 = ((red < 0 || red > 255) ? true : false);
				flag = flag2;
			}
			bool flag3 = flag;
			if (!flag3)
			{
				int red = rule.Green;
				bool flag2 = ((red < 0 || red > 255) ? true : false);
				flag3 = flag2;
			}
			bool flag4 = flag3;
			if (!flag4)
			{
				int red = rule.Blue;
				bool flag2 = ((red < 0 || red > 255) ? true : false);
				flag4 = flag2;
			}
			return flag4;
		}))
		{
			throw new ArgumentException("Las reglas Stage/Event v925 no son válidas.");
		}
	}
}
