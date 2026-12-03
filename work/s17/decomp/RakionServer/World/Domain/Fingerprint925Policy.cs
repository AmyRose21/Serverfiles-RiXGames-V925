using System;
using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class Fingerprint925Policy
{
	public readonly record struct Decision(string Fingerprint, bool ReportedApproved);

	public static Decision Resolve(string reported, string configured, IReadOnlyCollection<string> approved)
	{
		string text = (reported ?? "").Trim().ToUpperInvariant();
		if (!ClientHashPolicy.IsMd5(text) || (!string.Equals(text, configured, StringComparison.OrdinalIgnoreCase) && !Contains(approved, text)))
		{
			return new Decision((configured ?? "").ToUpperInvariant(), ReportedApproved: false);
		}
		return new Decision(text, ReportedApproved: true);
	}

	public static IReadOnlyCollection<string> ParseApproved(IEnumerable<string> lines)
	{
		HashSet<string> hashSet = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
		foreach (string line in lines)
		{
			string text = line.Trim();
			int num = text.IndexOf('#');
			if (num >= 0)
			{
				text = text.Substring(0, num).Trim();
			}
			if (ClientHashPolicy.IsMd5(text))
			{
				hashSet.Add(text.ToUpperInvariant());
			}
		}
		return hashSet;
	}

	private static bool Contains(IReadOnlyCollection<string> approved, string value)
	{
		foreach (string item in approved)
		{
			if (string.Equals(item, value, StringComparison.OrdinalIgnoreCase))
			{
				return true;
			}
		}
		return false;
	}
}
