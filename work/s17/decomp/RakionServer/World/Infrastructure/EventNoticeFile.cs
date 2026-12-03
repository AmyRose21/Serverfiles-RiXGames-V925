using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.CompilerServices;
using System.Text.Json;
using RakionServer.Common;

namespace RakionServer.World.Infrastructure;

public sealed class EventNoticeFile
{
	[CompilerGenerated]
	private string _003Cpath_003EP;

	public const string FileName = "aviso-evento.json";

	private DateTime? _lastWrite;

	public bool Active { get; private set; }

	public EventNoticeFile(string path)
	{
		_003Cpath_003EP = path;
		base._002Ector();
	}

	public void Reload()
	{
		DateTime? dateTime = (File.Exists(_003Cpath_003EP) ? new DateTime?(File.GetLastWriteTimeUtc(_003Cpath_003EP)) : null);
		if (dateTime == _lastWrite)
		{
			return;
		}
		_lastWrite = dateTime;
		if (!dateTime.HasValue)
		{
			Active = false;
			return;
		}
		try
		{
			Active = Parse(File.ReadAllText(_003Cpath_003EP));
			Log.Ok("event", "aviso del evento en el lobby {0}", Active ? "ACTIVO" : "apagado");
		}
		catch (Exception ex) when (((ex is JsonException || ex is KeyNotFoundException || ex is InvalidOperationException || ex is IOException) ? 1 : 0) != 0)
		{
			Active = false;
			Log.Error("event", "{0} inválido, el aviso queda apagado: {1}", _003Cpath_003EP, ex.Message);
		}
	}

	public static bool Parse(string json)
	{
		using JsonDocument jsonDocument = JsonDocument.Parse(json);
		return jsonDocument.RootElement.GetProperty("activo").GetBoolean();
	}
}
