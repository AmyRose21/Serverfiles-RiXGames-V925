using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.CompilerServices;
using System.Text.Json;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public sealed class LobbyAnnouncementsFile
{
	[CompilerGenerated]
	private string _003Cpath_003EP;

	public const string FileName = "anuncios-lobby.json";

	private DateTime? _lastWrite;

	public LobbyAnnouncementsConfig? Current { get; private set; }

	public LobbyAnnouncementsFile(string path)
	{
		_003Cpath_003EP = path;
		base._002Ector();
	}

	public bool Reload()
	{
		DateTime? dateTime = (File.Exists(_003Cpath_003EP) ? new DateTime?(File.GetLastWriteTimeUtc(_003Cpath_003EP)) : null);
		if (dateTime == _lastWrite)
		{
			return false;
		}
		_lastWrite = dateTime;
		if (!dateTime.HasValue)
		{
			Current = null;
			return true;
		}
		try
		{
			LobbyAnnouncementsConfig lobbyAnnouncementsConfig = Parse(File.ReadAllText(_003Cpath_003EP));
			string text = LobbyAnnouncementRules.Validate(lobbyAnnouncementsConfig);
			if (text != null)
			{
				throw new FormatException(text);
			}
			Current = lobbyAnnouncementsConfig;
			Log.Ok("event", "anuncios del lobby {0}: {1} anuncio(s), {2} min", lobbyAnnouncementsConfig.Enabled ? "HABILITADOS" : "apagados", lobbyAnnouncementsConfig.Messages.Count, lobbyAnnouncementsConfig.Minutes);
			return true;
		}
		catch (Exception ex) when (((ex is JsonException || ex is FormatException || ex is KeyNotFoundException || ex is InvalidOperationException || ex is IOException || ex is ArgumentException) ? 1 : 0) != 0)
		{
			Log.Error("event", "{0} inválido, se mantienen los anuncios anteriores: {1}", _003Cpath_003EP, ex.Message);
			return false;
		}
	}

	public static LobbyAnnouncementsConfig Parse(string json)
	{
		using JsonDocument jsonDocument = JsonDocument.Parse(json, new JsonDocumentOptions
		{
			CommentHandling = JsonCommentHandling.Skip,
			AllowTrailingCommas = true
		});
		JsonElement rootElement = jsonDocument.RootElement;
		JsonElement value;
		bool enabled = rootElement.TryGetProperty("habilitado", out value) && value.GetBoolean();
		JsonElement value2;
		int minutes = (rootElement.TryGetProperty("minutos", out value2) ? value2.GetInt32() : 0);
		JsonElement value3;
		int repeatSeconds = (rootElement.TryGetProperty("repetirCadaSegundos", out value3) ? value3.GetInt32() : 0);
		JsonElement value4;
		string sender = ((rootElement.TryGetProperty("remitente", out value4) && value4.ValueKind == JsonValueKind.String) ? value4.GetString() : "RiXGames");
		List<string> list = new List<string>();
		if (rootElement.TryGetProperty("anuncios", out var value5))
		{
			foreach (JsonElement item in value5.EnumerateArray())
			{
				string text;
				if (item.ValueKind == JsonValueKind.String)
				{
					text = item.GetString();
				}
				else
				{
					if (item.TryGetProperty("activo", out var value6) && !value6.GetBoolean())
					{
						continue;
					}
					text = ((item.TryGetProperty("texto", out var value7) && value7.ValueKind == JsonValueKind.String) ? value7.GetString() : null);
				}
				if (!string.IsNullOrWhiteSpace(text))
				{
					list.Add(text.Trim());
				}
			}
		}
		return new LobbyAnnouncementsConfig(enabled, minutes, repeatSeconds, sender, list);
	}
}
