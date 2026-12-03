using System;
using System.Linq;

namespace RakionServer.World.Domain;

public static class BoxContentRules
{
	private const int Core = 13005;

	private const int SuperCore = 13103;

	private const int Apatite = 13050;

	private const int Peridot = 13051;

	private const int Tanzanite = 13052;

	private const int ExpPack = 10125;

	private const int BeginnerStatBuff = 10124;

	private const int StatBuff100 = 10022;

	private const int StatBuff200 = 10023;

	private const int BonusPack = 10118;

	private const int GrowthNecklace = 19055;

	private const int PuCard = 10000;

	private const int EventCore = 13006;

	public const byte AdventurerMaxLevel = 5;

	public const int RandomCube = 10098;

	public static readonly BoxSpec RandomCubeSpec = Pick(BoxPrize.From(PrizePool.LuckyMix, 6), BoxPrize.Of(10000), BoxPrize.Of(10081)with
	{
		Weight = 2
	}, BoxPrize.Of(10079), BoxPrize.Of(10237));

	public const int FirstPieceCapsule = 10046;

	public const int LastPieceCapsule = 10072;

	private static readonly byte[] CapsuleShops = new byte[3] { 1, 2, 0 };

	public static BoxSpec? For(int itemId)
	{
		int num;
		if (itemId >= 10088)
		{
			if (itemId >= 10126)
			{
				if (itemId <= 10130)
				{
					return Fixed(BoxPrize.Of(10124), BoxPrize.Of(10125), BoxPrize.Of(10193), BoxPrize.Of(10085));
				}
				switch (itemId)
				{
				case 10173:
					return Level(1, BoxPrize.Set("Golden Dragon"), BoxPrize.Of(8000, 3), BoxPrize.Of(10125), BoxPrize.Of(10124), BoxPrize.Of(13005, 3), BoxPrize.Of(10174));
				case 10174:
					return Level(5, BoxPrize.Set("DragonScale"), BoxPrize.Of(8098), BoxPrize.Of(19041), BoxPrize.Of(19546), BoxPrize.Of(13005, 3), BoxPrize.Of(10175));
				case 10175:
					return Level(10, BoxPrize.Set("Night Watch"), BoxPrize.Of(8141), BoxPrize.Of(10106), BoxPrize.Of(13050, 3), BoxPrize.Of(13005, 3), BoxPrize.Of(10176));
				case 10176:
					return Level(15, BoxPrize.Set("Wind"), BoxPrize.Of(8074), BoxPrize.Of(10084, 2), BoxPrize.Of(17001), BoxPrize.Of(13005, 3), BoxPrize.Of(10177));
				case 10177:
					return Level(20, BoxPrize.Set("Jewel"), BoxPrize.Of(8034), BoxPrize.Of(15102, 2), BoxPrize.Of(13051, 3), BoxPrize.Of(13005, 3), BoxPrize.Of(10178));
				case 10178:
					return Level(25, BoxPrize.Set("Easter"), BoxPrize.Of(8005), BoxPrize.Of(13103), BoxPrize.Of(10032), BoxPrize.Of(13005, 3), BoxPrize.Of(10179));
				case 10179:
					return Level(30, BoxPrize.Set("Darkness"), BoxPrize.Of(8055), BoxPrize.Of(10136), BoxPrize.Of(15307, 2), BoxPrize.Of(13005, 3), BoxPrize.Of(10180));
				case 10180:
					return Level(35, BoxPrize.Set("Icarus"), BoxPrize.Of(8108), BoxPrize.Of(19055), BoxPrize.Of(18001, 3), BoxPrize.Of(13005, 3), BoxPrize.Of(10181));
				case 10181:
					return Level(40, BoxPrize.Set("Bolivar2"), BoxPrize.Of(8109), BoxPrize.Of(10164), BoxPrize.Of(13052, 3), BoxPrize.Of(13005, 3), BoxPrize.Of(10103));
				case 10227:
					return Level(6, BoxPrize.Of(10110));
				case 10228:
					return Level(16, BoxPrize.Of(10193));
				case 10229:
					return Level(26, BoxPrize.Of(10078));
				case 10230:
					return Level(36, BoxPrize.Of(10183));
				case 10231:
					return Level(46, BoxPrize.Of(10084));
				case 10232:
					return Level(56, BoxPrize.Of(10035));
				case 10233:
					return Level(66, BoxPrize.Of(10161));
				case 10234:
					return Level(76, BoxPrize.Of(10147));
				case 10235:
					return Level(86, BoxPrize.Of(10188));
				case 10236:
					return Level(96, BoxPrize.Of(13103));
				case 10242:
					return Level(0, BoxPrize.Of(10118), BoxPrize.Of(10022), BoxPrize.Of(10078));
				case 10250:
					return Level(0, BoxPrize.Of(10254), BoxPrize.Of(10022), BoxPrize.Of(19055));
				case 10251:
					return Level(0, BoxPrize.Of(10253), BoxPrize.Of(10022), BoxPrize.Of(10125));
				case 10252:
					return Level(0, BoxPrize.Of(10253), BoxPrize.Of(10023), BoxPrize.Of(10118));
				case 10259:
					return Level(0, BoxPrize.Of(10258), BoxPrize.Of(10022), BoxPrize.Of(19055));
				case 10257:
					return Level(0, BoxPrize.Of(10125), BoxPrize.Of(10022), BoxPrize.Of(19055));
				case 10219:
				case 10220:
				case 10221:
				case 10222:
					return Pick(BoxPrize.From(PrizePool.LuckyMix));
				case 10155:
					return Fixed(BoxPrize.RandomClassSet("Noblesse"));
				case 10218:
					return Fixed(BoxPrize.RandomClassSet("Pirate"));
				case 10244:
					return Fixed(BoxPrize.RandomClassSet("G.Reaper"));
				case 10132:
				case 10150:
					break;
				case 10131:
				case 10226:
					return Pick(BoxPrize.From(PrizePool.UniqueCreature));
				case 10133:
					return Pick(BoxPrize.From(PrizePool.CircleGem));
				case 10134:
					return Pick(BoxPrize.From(PrizePool.SquareGem));
				case 10135:
					return Pick(BoxPrize.From(PrizePool.HexagonGem));
				case 10137:
					return Pick(BoxPrize.From(PrizePool.SClassGem));
				case 10138:
					return Pick(BoxPrize.From(PrizePool.PremiumGem));
				case 10156:
					return Pick(BoxPrize.From(PrizePool.Creature));
				case 10157:
					return Pick(BoxPrize.From(PrizePool.Creature, 4), BoxPrize.From(PrizePool.KingCreature));
				case 10158:
					return Pick(BoxPrize.From(PrizePool.Creature), BoxPrize.From(PrizePool.KingCreature));
				case 10245:
					return Pick(BoxPrize.From(PrizePool.Accessory));
				case 10246:
					return Pick(BoxPrize.From(PrizePool.Creature, 3), BoxPrize.From(PrizePool.KingCreature));
				case 10194:
					return Pick(BoxPrize.From(PrizePool.KingCreature));
				case 10247:
					return Pick(BoxPrize.From(PrizePool.ExItem));
				case 10151:
					return Pick(BoxPrize.From(PrizePool.Dye));
				case 10159:
					return Pick(BoxPrize.From(PrizePool.LuckyMix, 6), BoxPrize.Of(10237), BoxPrize.Of(10000), BoxPrize.Of(13006));
				case 10162:
					return Pick(BoxPrize.From(PrizePool.LuckyMix, 6), BoxPrize.Of(10160), BoxPrize.Of(10000), BoxPrize.Of(13006));
				case 10214:
					return Fixed(BoxPrize.Of(12100), BoxPrize.Of(19055), BoxPrize.Of(10209));
				default:
					goto IL_0d44;
				}
			}
			else
			{
				if (itemId <= 10092)
				{
					return Fixed(BoxPrize.Of(10118), BoxPrize.Of(10125), BoxPrize.Of(10103), BoxPrize.Of(10023), BoxPrize.Of(10201));
				}
				if (itemId != 10110)
				{
					switch (itemId)
					{
					case 10117:
						return Fixed(BoxPrize.RandomClassSet("Risingsun"));
					case 10123:
						return Fixed(BoxPrize.RandomClassSet("Wind"));
					}
					num = 1;
					goto IL_0d4e;
				}
			}
			return Pick(BoxPrize.From(PrizePool.ShopEquipment, 4), BoxPrize.From(PrizePool.ExItem));
		}
		switch (itemId)
		{
		case 10046:
		case 10047:
		case 10048:
		case 10049:
		case 10050:
		case 10051:
		case 10052:
		case 10053:
		case 10054:
		case 10055:
		case 10056:
		case 10057:
		case 10058:
		case 10059:
		case 10060:
		case 10061:
		case 10062:
		case 10063:
		case 10064:
		case 10065:
		case 10066:
		case 10067:
		case 10068:
		case 10069:
		case 10070:
		case 10071:
		case 10072:
			return PieceCapsule(itemId - 10046);
		case 10087:
			return Fixed(BoxPrize.Of(10118), BoxPrize.Of(10125), BoxPrize.Of(10103), BoxPrize.Of(10104), BoxPrize.Of(10147));
		}
		num = 2;
		goto IL_0d4e;
		IL_0d4e:
		if (!IsAdventurerPackage(itemId))
		{
			switch (num)
			{
			case 0:
				switch (itemId)
				{
				case 10141:
					return Pick(BoxPrize.From(PrizePool.LuckyMix, 2), BoxPrize.From(PrizePool.ShopEquipment));
				case 10140:
				case 10145:
				case 10146:
				case 10153:
				case 10154:
				case 10215:
				case 10217:
				case 10223:
				case 10239:
				case 10243:
					break;
				default:
					goto IL_0df8;
				}
				goto IL_0ddf;
			case 1:
				if (itemId == 10116 || itemId == 10122)
				{
					goto IL_0ddf;
				}
				goto IL_0df8;
			case 2:
				goto IL_0df8;
				IL_0ddf:
				return Pick(BoxPrize.From(PrizePool.LuckyMix));
				IL_0df8:
				return null;
			}
		}
		return Fixed(BoxPrize.Of(10193), BoxPrize.Of(10125), BoxPrize.Of(10124), BoxPrize.Of(10085), BoxPrize.Of(13005, 3));
		IL_0d44:
		num = 0;
		goto IL_0d4e;
	}

	public static bool IsBox(int itemId)
	{
		return For(itemId) != null;
	}

	public static bool GoesToPost(int itemId)
	{
		bool flag;
		switch (itemId)
		{
		case 10087:
		case 10088:
		case 10089:
		case 10090:
		case 10091:
		case 10092:
		case 10126:
		case 10127:
		case 10128:
		case 10129:
		case 10130:
		case 10214:
			flag = true;
			break;
		default:
			flag = false;
			break;
		}
		if (!flag)
		{
			return IsAdventurerPackage(itemId);
		}
		return true;
	}

	public static bool IsAdventurerPackage(int itemId)
	{
		switch (itemId)
		{
		case 10077:
		case 10108:
		case 10115:
		case 10139:
		case 10149:
		case 10152:
		case 10160:
		case 10196:
		case 10216:
		case 10237:
			return true;
		default:
			return false;
		}
	}

	private static BoxSpec PieceCapsule(int index)
	{
		byte type = (byte)(index / 3);
		byte favored = CapsuleShops[index % 3];
		return Pick(CapsuleShops.Select((byte shop) => BoxPrize.PieceOf(type, shop, (shop == favored) ? 6 : 2)).ToArray());
	}

	private static BoxSpec Level(byte minLevel, params BoxPrize[] prizes)
	{
		return new BoxSpec(minLevel, prizes, Array.Empty<BoxPrize>());
	}

	private static BoxSpec Fixed(params BoxPrize[] prizes)
	{
		return new BoxSpec(0, prizes, Array.Empty<BoxPrize>());
	}

	private static BoxSpec Pick(params BoxPrize[] choices)
	{
		return new BoxSpec(0, Array.Empty<BoxPrize>(), choices);
	}
}
