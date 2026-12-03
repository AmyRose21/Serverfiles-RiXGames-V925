using System.Text.RegularExpressions;

namespace RakionServer.World.Domain;

public static class ClanRules
{
	public const int CreateItem = 10112;

	public const int RenameItem = 10113;

	public const int EmblemItem = 10114;

	public const byte NoGrade = 0;

	public const byte Member = 2;

	public const byte Submaster = 3;

	public const byte Master = 4;

	public const int MaxMembers = 99;

	public const int MaxSubmasters = 5;

	public const int MaxPendingRequests = 20;

	public const int TextLength = 200;

	private static readonly Regex NamePattern = new Regex("\\A[A-Za-z0-9]{2,12}\\z", RegexOptions.CultureInvariant);

	public static bool IsValidName(string name)
	{
		return NamePattern.IsMatch(name);
	}

	public static bool IsGrade(byte grade)
	{
		if ((uint)(grade - 2) <= 2u)
		{
			return true;
		}
		return false;
	}

	public static bool CanKick(byte actorGrade, byte targetGrade, bool self)
	{
		if (!self && targetGrade != 4)
		{
			return actorGrade switch
			{
				3 => targetGrade == 2, 
				4 => true, 
				_ => false, 
			};
		}
		return false;
	}

	public static bool CanSetGrade(byte actorGrade, byte targetGrade, byte newGrade, bool self, int submasters)
	{
		if (actorGrade == 4 && !self && IsGrade(newGrade) && targetGrade != 0 && newGrade != targetGrade)
		{
			if (newGrade == 3)
			{
				return submasters < 5;
			}
			return true;
		}
		return false;
	}

	public static bool CanManage(byte grade)
	{
		if ((uint)(grade - 3) <= 1u)
		{
			return true;
		}
		return false;
	}
}
