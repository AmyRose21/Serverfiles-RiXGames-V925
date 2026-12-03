using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public sealed class Blowfish925
{
	private readonly uint[] _p = (uint[])Blowfish925Tables.P.Clone();

	private readonly uint[] _s = (uint[])Blowfish925Tables.S.Clone();

	public Blowfish925(ReadOnlySpan<byte> key)
	{
		if (key.IsEmpty)
		{
			throw new ArgumentException("Clave vacía", "key");
		}
		int num = 0;
		for (int i = 0; i < 18; i++)
		{
			uint num2 = 0u;
			int num3 = 0;
			while (num3 < 4)
			{
				num2 = (num2 << 8) | key[num];
				num3++;
				num = (num + 1) % key.Length;
			}
			_p[i] ^= num2;
		}
		uint l = 0u;
		uint r = 0u;
		for (int j = 0; j < 18; j += 2)
		{
			Encrypt(ref l, ref r);
			_p[j] = l;
			_p[j + 1] = r;
		}
		for (int k = 0; k < 1024; k += 2)
		{
			Encrypt(ref l, ref r);
			_s[k] = l;
			_s[k + 1] = r;
		}
	}

	private uint F(uint x)
	{
		return ((_s[x >> 24] + _s[256 + ((x >> 16) & 0xFF)]) ^ _s[512 + ((x >> 8) & 0xFF)]) + _s[768 + (x & 0xFF)];
	}

	public void Encrypt(ref uint l, ref uint r)
	{
		uint num2;
		uint num;
		for (int i = 0; i < 16; i++)
		{
			l ^= _p[i];
			r ^= F(l);
			num = r;
			num2 = l;
			l = num;
			r = num2;
		}
		num2 = r;
		num = l;
		l = num2;
		r = num;
		r ^= _p[16];
		l ^= _p[17];
	}

	public void Decrypt(ref uint l, ref uint r)
	{
		uint num3;
		uint num2;
		for (int num = 17; num > 1; num--)
		{
			l ^= _p[num];
			r ^= F(l);
			num2 = r;
			num3 = l;
			l = num2;
			r = num3;
		}
		num3 = r;
		num2 = l;
		l = num3;
		r = num2;
		r ^= _p[1];
		l ^= _p[0];
	}

	public void TransformBlock(Span<byte> block, bool encrypt)
	{
		uint l = BinaryPrimitives.ReadUInt32LittleEndian(block);
		ref Span<byte> reference = ref block;
		uint r = BinaryPrimitives.ReadUInt32LittleEndian(reference.Slice(4, reference.Length - 4));
		if (encrypt)
		{
			Encrypt(ref l, ref r);
		}
		else
		{
			Decrypt(ref l, ref r);
		}
		BinaryPrimitives.WriteUInt32LittleEndian(block, l);
		reference = ref block;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(4, reference.Length - 4), r);
	}
}
