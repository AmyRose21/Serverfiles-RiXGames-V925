using System;
using System.Collections.Generic;
using System.IO;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public static class Fingerprint925Allowlist
{
	public static IReadOnlyCollection<string> Load()
	{
		string text = Environment.GetEnvironmentVariable("RAKION_APPROVED_FINGERPRINTS925") ?? "";
		if (text.Length == 0 || !File.Exists(text))
		{
			return (IReadOnlyCollection<string>)(object)Array.Empty<string>();
		}
		try
		{
			return Fingerprint925Policy.ParseApproved(File.ReadAllLines(text));
		}
		catch (IOException ex)
		{
			Log.Warn("integrity", "lista de huellas v925 ilegible ({0}): {1}", text, ex.Message);
			return (IReadOnlyCollection<string>)(object)Array.Empty<string>();
		}
	}
}
