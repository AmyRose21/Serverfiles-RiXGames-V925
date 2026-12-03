using System;
using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public sealed class AchievementCatalog
{
	public IReadOnlyList<AchievementDefinition> Main { get; }

	public IReadOnlyList<SubAchievementDefinition> Sub { get; }

	public IReadOnlyList<AchievementEffectDefinition> Effects { get; }

	public AchievementCatalog(IReadOnlyList<AchievementDefinition> main, IReadOnlyList<SubAchievementDefinition> sub, IReadOnlyList<AchievementEffectDefinition> effects)
	{
		Main = main ?? throw new ArgumentNullException("main");
		Sub = sub ?? throw new ArgumentNullException("sub");
		Effects = effects ?? throw new ArgumentNullException("effects");
		if (Main.Count == 0 || Sub.Count == 0 || Effects.Count == 0 || Main.Any((AchievementDefinition x) => x.Id <= 0 || string.IsNullOrWhiteSpace(x.Title)) || (from x in Main
			group x by x.Id).Any((IGrouping<int, AchievementDefinition> g) => g.Count() != 1) || (from x in Sub
			group x by x.Id).Any((IGrouping<int, SubAchievementDefinition> g) => g.Count() != 1) || (from x in Effects
			group x by x.Id).Any((IGrouping<int, AchievementEffectDefinition> g) => g.Count() != 1))
		{
			throw new ArgumentException("El catálogo de logros v925 no es válido.");
		}
	}
}
