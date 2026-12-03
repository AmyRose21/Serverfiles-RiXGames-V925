using System;
using System.IO;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using RakionServer.Common;
using RakionServer.World.Database;

namespace RakionServer.World;

internal static class Program
{
	private static async Task<int> Main(string[] args)
	{
		Console.OutputEncoding = Encoding.UTF8;
		Log.Info("boot", "==================================================");
		Log.Info("boot", " Rakion World Server (.NET) — reconstruido del exe");
		Log.Info("boot", "==================================================");
		string text = ResolveIniPath(args);
		Log.Info("boot", "config: {0}", text);
		WorldConfig worldConfig = WorldConfig.Load(text);
		worldConfig.LogSummary();
		GameText.LoadNextTo(text);
		if (PacketCrypto.SelfTest())
		{
			Log.Ok("crypto", "AES self-test OK (clave/IV del worldserv.exe, canal lobby cifrado)");
		}
		else
		{
			Log.Error("crypto", "AES self-test FALLÓ — cifra inconsistente");
		}
		WorldDatabase db = new WorldDatabase(worldConfig.Db, worldConfig.UserDb);
		WorldServer server = new WorldServer(worldConfig, db);
		CancellationTokenSource stop = new CancellationTokenSource();
		Console.CancelKeyPress += delegate(object? _, ConsoleCancelEventArgs e)
		{
			e.Cancel = true;
			RequestStop();
		};
		AppDomain.CurrentDomain.ProcessExit += delegate
		{
			RequestStop();
		};
		try
		{
			await server.StartAsync();
		}
		catch (Exception ex)
		{
			Log.Error("boot", "No se pudo iniciar: {0}", ex);
			return 1;
		}
		Log.Info("boot", "En funcionamiento. Presiona Ctrl+C para detenerlo.");
		try
		{
			await Task.Delay(-1, stop.Token);
		}
		catch (OperationCanceledException)
		{
		}
		Log.Info("boot", "Deteniendo World...");
		server.Stop();
		return 0;
		void RequestStop()
		{
			try
			{
				if (!stop.IsCancellationRequested)
				{
					stop.Cancel();
				}
			}
			catch (ObjectDisposedException)
			{
			}
		}
	}

	private static string ResolveIniPath(string[] args)
	{
		if (args.Length != 0 && args[0].Length > 0)
		{
			return args[0];
		}
		string text = Environment.GetEnvironmentVariable("RAKION_WORLD_INI") ?? "";
		if (text.Length > 0)
		{
			return text;
		}
		return Path.Combine(Environment.CurrentDirectory, "worldserver.ini");
	}
}
