using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.CompilerServices;
using System.Text.Json;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public sealed class EventSwitchFile<T>
{
	[CompilerGenerated]
	private string _003Cpath_003EP;

	[CompilerGenerated]
	private Func<JsonElement, T> _003Cparse_003EP;

	[CompilerGenerated]
	private Func<T, string?> _003Cvalidate_003EP;

	[CompilerGenerated]
	private T _003Cfallback_003EP;

	[CompilerGenerated]
	private string _003Clabel_003EP;

	private DateTime? _lastWrite;

	public T Current { get; private set; }

	public EventSwitchFile(string path, Func<JsonElement, T> parse, Func<T, string?> validate, T fallback, string label)
	{
		_003Cpath_003EP = path;
		_003Cparse_003EP = parse;
		_003Cvalidate_003EP = validate;
		_003Cfallback_003EP = fallback;
		_003Clabel_003EP = label;
		Current = _003Cfallback_003EP;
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
			Current = _003Cfallback_003EP;
			return;
		}
		try
		{
			T val = EventSwitchFiles.Parse(File.ReadAllText(_003Cpath_003EP), _003Cparse_003EP);
			string text = _003Cvalidate_003EP(val);
			if (text != null)
			{
				throw new FormatException(text);
			}
			Current = val;
			Log.Ok("event", "{0}: {1}", _003Clabel_003EP, Describe(val));
		}
		catch (Exception ex) when (((ex is JsonException || ex is FormatException || ex is KeyNotFoundException || ex is InvalidOperationException || ex is IOException || ex is OverflowException || ex is ArgumentException) ? 1 : 0) != 0)
		{
			Log.Error("event", "{0} inválido, se mantiene la configuración anterior: {1}", _003Cpath_003EP, ex.Message);
		}
	}

	private static string Describe(T config)
	{
		EventSwitch eventSwitch2 = ((config is EventSwitch eventSwitch) ? eventSwitch : ((config is HotTimeConfig hotTimeConfig) ? hotTimeConfig.Switch : ((config is OnePlusOneConfig onePlusOneConfig) ? onePlusOneConfig.Switch : ((config is ReferrerConfig referrerConfig) ? referrerConfig.Switch : ((!(config is IEventSwitchConfig eventSwitchConfig)) ? null : eventSwitchConfig.Switch)))));
		EventSwitch eventSwitch3 = eventSwitch2;
		if (eventSwitch3 == null)
		{
			return "cargado";
		}
		return (eventSwitch3.Active ? "ACTIVO" : "apagado") + ((eventSwitch3.Windows.Count > 0) ? $" ({eventSwitch3.Windows.Count} ventana(s))" : "");
	}
}
