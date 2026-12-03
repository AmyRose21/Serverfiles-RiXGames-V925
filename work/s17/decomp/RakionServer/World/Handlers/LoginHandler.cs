using System;
using System.Threading.Tasks;
using RakionServer.Common;
using RakionServer.World.Domain;
using RakionServer.World.Infrastructure;
using RakionServer.World.Network;

namespace RakionServer.World.Handlers;

public static class LoginHandler
{
	public static async Task HandleAsync(WorldServer server, ClientSession s, byte[] payload)
	{
		if (server.Locked)
		{
			Log.Warn("login", "[{0}] servidor travado -> DISC {1}", s.Slot, (byte)18);
			s.Disconnect(18);
			return;
		}
		if (s.SlotActive || s.SecondActive)
		{
			Log.Warn("login", "[{0}] slot ja en uso -> DISC {1}", s.Slot, (byte)19);
			s.Disconnect(19);
			return;
		}
		if (server.CurrentUsers >= server.MaxUser)
		{
			Log.Warn("login", "[{0}] servidor cheio ({1}/{2})", s.Slot, server.CurrentUsers, server.MaxUser);
			s.SendLoginError(10);
			return;
		}
		PacketReader packetReader = new PacketReader(payload);
		byte b = packetReader.Byte();
		string text = packetReader.CString(33);
		s.VerifyMode = b;
		Log.Info("login", "[{0}] login verifyMode={1}", s.Slot, b);
		ResolveFingerprint925(s, text);
		if (!ClientHashPolicy.LoginAccepted(b, text, server.Config.ClientHashes))
		{
			Log.Warn("integrity", "[{0}] MD5 del ingreso rechazado (mode={1})", s.Slot, b);
			s.SendLoginError(8);
			return;
		}
		string text2 = packetReader.CString(18);
		if (text2.Length > 16)
		{
			Log.Warn("login", "[{0}] field2 longo ({1}) — clamp p/ {2} (sin DISC, igual al patch del original)", s.Slot, text2.Length, 16);
			text2 = text2.Substring(0, 16);
		}
		if (!packetReader.TryCString(22, out string value))
		{
			Log.Warn("login", "[{0}] campo de credencial v925 incompleto (datos ocultos)", s.Slot);
			return;
		}
		if (value.Length > 20)
		{
			Log.Warn("login", "[{0}] field3 longo ({1}) — clamp p/ {2}", s.Slot, value.Length, 20);
			value = value.Substring(0, 20);
		}
		ushort tail = (ushort)(packetReader.CanRead(2) ? packetReader.UInt16() : 0);
		await server.OnLoginSuccessAsync(s, text2, value, tail);
	}

	private static void ResolveFingerprint925(ClientSession s, string reported)
	{
		string text = Environment.GetEnvironmentVariable("RAKION_CLIENT_FINGERPRINT925") ?? "";
		Fingerprint925Policy.Decision decision = Fingerprint925Policy.Resolve(reported, text, Fingerprint925Allowlist.Load());
		s.Fingerprint925 = decision.Fingerprint;
		if (!decision.ReportedApproved)
		{
			Log.Warn("integrity", "[{0}] huella v925 no aprobada: {1} (configurada {2}); el cliente cerrará al seleccionar personaje. Si editaste tu XFS: .\\servidor.ps1 aprobar-huella", s.Slot, (reported.Length == 0) ? "<vacía>" : reported.ToUpperInvariant(), text.ToUpperInvariant());
		}
	}
}
