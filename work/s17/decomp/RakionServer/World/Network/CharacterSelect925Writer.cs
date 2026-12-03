using System;
using System.Buffers.Binary;
using System.Security.Cryptography;
using System.Text;

namespace RakionServer.World.Network;

public static class CharacterSelect925Writer
{
	public static byte[] BuildGold(uint gold)
	{
		byte[] obj = new byte[6] { 227, 0, 0, 0, 0, 0 };
		BinaryPrimitives.WriteUInt32LittleEndian(obj.AsSpan(2), gold);
		return obj;
	}

	public static byte[] BuildBalances(uint gold, uint cash, uint rcash)
	{
		byte[] obj = new byte[14]
		{
			244, 0, 0, 0, 0, 0, 0, 0, 0, 0,
			0, 0, 0, 0
		};
		BinaryPrimitives.WriteUInt32LittleEndian(obj.AsSpan(2), gold);
		BinaryPrimitives.WriteUInt32LittleEndian(obj.AsSpan(6), cash);
		BinaryPrimitives.WriteUInt32LittleEndian(obj.AsSpan(10), rcash);
		return obj;
	}

	public static byte[] BuildInventory(byte status, string account, string fingerprint, uint serverTime)
	{
		byte[] array = new byte[44];
		array[0] = 44;
		array[2] = status;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(3), serverTime);
		string text = AccountFingerprintSignature(account, fingerprint);
		Encoding.ASCII.GetBytes(text, array.AsSpan(11, 32));
		return array;
	}

	public static string AccountFingerprintSignature(string account, string fingerprint)
	{
		if (fingerprint.Length != 32 || !IsHex(fingerprint) || account.Contains('\0') || account.Length > 16)
		{
			throw new ArgumentException("Cuenta o huella v925 no válida.");
		}
		return Convert.ToHexString(MD5.HashData(Encoding.ASCII.GetBytes(fingerprint.ToUpperInvariant() + account)));
	}

	public static byte[] Build(byte status, string account, string fingerprint, int questId)
	{
		if (fingerprint.Length != 32 || !IsHex(fingerprint))
		{
			throw new ArgumentException("Falta calcular la huella de los archivos del cliente v925.");
		}
		if (account.Contains('\0') || account.Length > 16)
		{
			throw new ArgumentException("Cuenta fuera de los límites de v925.");
		}
		string text = Convert.ToHexString(MD5.HashData(Encoding.ASCII.GetBytes(account + fingerprint.ToUpperInvariant())));
		byte[] array = new byte[40];
		array[0] = 20;
		array[2] = status;
		Encoding.ASCII.GetBytes(text, array.AsSpan(3, 32));
		BinaryPrimitives.WriteInt32LittleEndian(array.AsSpan(36), questId);
		return array;
	}

	private static bool IsHex(string s)
	{
		foreach (char c in s)
		{
			if ((c < '0' || c > '9') && (c < 'a' || c > 'f') && (c < 'A' || c > 'F'))
			{
				return false;
			}
		}
		return true;
	}
}
