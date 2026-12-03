using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Xml;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public static class QuestXmlParser
{
	public static RepeatableQuestData Parse(string xml)
	{
		XmlReaderSettings settings = new XmlReaderSettings
		{
			ConformanceLevel = ConformanceLevel.Fragment,
			DtdProcessing = DtdProcessing.Prohibit,
			IgnoreComments = true,
			IgnoreWhitespace = true
		};
		List<QuestDefinition> list = new List<QuestDefinition>();
		List<QuestReward> list2 = new List<QuestReward>();
		List<QuestScrollEntry> list3 = new List<QuestScrollEntry>();
		using XmlReader xmlReader = XmlReader.Create(new StringReader(xml), settings);
		while (xmlReader.Read())
		{
			if (xmlReader.NodeType == XmlNodeType.Element)
			{
				switch (xmlReader.Name)
				{
				case "Quest":
					list.Add(ReadQuest(xmlReader));
					break;
				case "Reward":
					list2.Add(ReadReward(xmlReader));
					break;
				case "Item":
					list3.Add(ReadScrollEntry(xmlReader));
					break;
				}
			}
		}
		return new RepeatableQuestData(list, list2, list3);
	}

	private static QuestDefinition ReadQuest(XmlReader reader)
	{
		return new QuestDefinition(Int(reader, "ID"), Text(reader, "Desc"), (byte)Int(reader, "Type", 0, 255), Int(reader, "Condition"), (byte)Int(reader, "LimitTime", 0, 255), (uint)Int(reader, "Exp"), (uint)Int(reader, "Gold"), (uint)Int(reader, "EventPoint"), Int(reader, "Constant"));
	}

	private static QuestReward ReadReward(XmlReader reader)
	{
		return new QuestReward(Int(reader, "QuestID"), Int(reader, "ItemID"), (byte)Int(reader, "Level", 0, 255), (uint)Int(reader, "LimitTime"), Text(reader, "Repost") == "T", Text(reader, "PostMessage"));
	}

	private static QuestScrollEntry ReadScrollEntry(XmlReader reader)
	{
		return new QuestScrollEntry(Int(reader, "ItemID"), Int(reader, "QuestID"), Int(reader, "Rate"));
	}

	private static string Text(XmlReader reader, string name)
	{
		return reader.GetAttribute(name)?.Trim() ?? throw new InvalidDataException($"quest.xml: <{reader.Name}> sin atributo {name}.");
	}

	private static int Int(XmlReader reader, string name, int min = 0, int max = int.MaxValue)
	{
		string text = Text(reader, name);
		if (!int.TryParse(text, NumberStyles.None, CultureInfo.InvariantCulture, out var result) || result < min || result > max)
		{
			throw new InvalidDataException($"quest.xml: <{reader.Name}> {name}=\"{text}\" fuera de rango.");
		}
		return result;
	}
}
