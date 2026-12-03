using System;
using System.Globalization;
using System.IO;
using System.Runtime.CompilerServices;
using System.Xml;
using System.Xml.Linq;
using RakionServer.Common;

namespace RakionServer.World.Infrastructure;

public sealed class EventPercentagesFile
{
	[CompilerGenerated]
	private string _003Cpath_003EP;

	public const string FileName = "eventos-porcentajes.xml";

	private static readonly TimeSpan RecheckEvery = TimeSpan.FromSeconds(1L);

	private DateTime? _lastWrite;

	private DateTime _checkedAt;

	public EventPercentages Current { get; private set; }

	public EventPercentagesFile(string path)
	{
		_003Cpath_003EP = path;
		_checkedAt = DateTime.MinValue;
		Current = EventPercentages.None;
		base._002Ector();
	}

	public void Reload()
	{
		DateTime utcNow = DateTime.UtcNow;
		if (utcNow - _checkedAt < RecheckEvery)
		{
			return;
		}
		_checkedAt = utcNow;
		DateTime? dateTime = (File.Exists(_003Cpath_003EP) ? new DateTime?(File.GetLastWriteTimeUtc(_003Cpath_003EP)) : null);
		if (dateTime == _lastWrite)
		{
			return;
		}
		_lastWrite = dateTime;
		if (!dateTime.HasValue)
		{
			Current = EventPercentages.None;
			return;
		}
		try
		{
			Current = Parse(File.ReadAllText(_003Cpath_003EP));
			Log.Ok("event", "{0} cargado", "eventos-porcentajes.xml");
		}
		catch (Exception ex) when (((ex is FormatException || ex is XmlException || ex is IOException || ex is OverflowException) ? 1 : 0) != 0)
		{
			Log.Error("event", "{0} inválido, se mantienen los porcentajes anteriores: {1}", _003Cpath_003EP, ex.Message);
		}
	}

	public static EventPercentages Parse(string xml)
	{
		XElement root = XDocument.Parse(xml).Root ?? throw new FormatException("sin elemento raíz");
		return new EventPercentages(Multiplier(root, "HotTime", "Exp"), Multiplier(root, "HotTime", "Oro"), Whole(root, "DescuentoHorario", "Porcentaje", 1, 99), Whole(root, "SorteoOro", "Probabilidad", 0, 100), Whole(root, "CriaturaRonda", "ProbabilidadRonda", 0, 100), Whole(root, "Navidad", "ProbabilidadRonda", 0, 100), Category(root, "DescuentoHorario"), Category(root, "UnoMasUno"), Whole(root, "Letras", "ProbabilidadCaja", 0, 100), Whole(root, "CajaBoss", "Probabilidad", 0, 100));
	}

	private static string? Attribute(XElement root, string element, string name)
	{
		string text = ((string?)root.Element(element)?.Attribute(name))?.Trim();
		if (text == null || text.Length <= 0)
		{
			return null;
		}
		return text;
	}

	private static byte? Category(XElement root, string element)
	{
		string text = Attribute(root, element, "Categoria")?.ToLowerInvariant();
		switch (text)
		{
		case null:
			return null;
		case "cash":
			return 0;
		case "oro":
		case "gold":
			return (byte)1;
		case "ambos":
		case "todo":
			return (byte)2;
		default:
			throw new FormatException(element + "/Categoria: cash, oro o ambos (no '" + text + "')");
		}
	}

	private static double? Multiplier(XElement root, string element, string name)
	{
		string text = Attribute(root, element, name);
		if (text == null)
		{
			return null;
		}
		double num = double.Parse(text.Replace(',', '.'), CultureInfo.InvariantCulture);
		if ((num < 1.0 || num > 20.0) ? true : false)
		{
			throw new FormatException(element + "/" + name + ": multiplicador 1..20");
		}
		return num;
	}

	private static int? Whole(XElement root, string element, string name, int min, int max)
	{
		string text = Attribute(root, element, name);
		if (text == null)
		{
			return null;
		}
		int num = int.Parse(text, CultureInfo.InvariantCulture);
		if (num < min || num > max)
		{
			throw new FormatException($"{element}/{name}: {min}..{max}");
		}
		return num;
	}
}
