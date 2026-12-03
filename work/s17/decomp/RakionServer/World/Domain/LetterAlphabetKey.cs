using System.Linq;

namespace RakionServer.World.Domain;

public static class LetterAlphabetKey
{
	public const string DefaultSource = "evento-letras.json";

	public static string Of(LetterEventConfig config, string? source, int? windowYear)
	{
		string value = string.Join(",", from letter in config.Letters
			select letter.Id into id
			orderby id
			select id);
		string value2 = string.Join(";", config.Words.Select((WordDef word) => string.Join(",", word.Letters)));
		string value3 = ((source != null && windowYear.HasValue) ? ("@" + windowYear.GetValueOrDefault()) : "");
		return $"{source ?? "evento-letras.json"}{value3}#{value}#{value2}";
	}
}
