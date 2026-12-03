using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Runtime.CompilerServices;
using System.Text;
using System.Text.RegularExpressions;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public static class DecomposeTable925Loader
{
	[CompilerGenerated]
	private sealed class _003CRows_003Ed__9 : IEnumerable<Dictionary<string, int>>, IEnumerable, IEnumerator<Dictionary<string, int>>, IEnumerator, IDisposable
	{
		private int _003C_003E1__state;

		private Dictionary<string, int> _003C_003E2__current;

		private int _003C_003El__initialThreadId;

		private Regex pattern;

		public Regex _003C_003E3__pattern;

		private string text;

		public string _003C_003E3__text;

		private IEnumerator _003C_003E7__wrap1;

		Dictionary<string, int> IEnumerator<Dictionary<string, int>>.Current
		{
			[DebuggerHidden]
			get
			{
				return _003C_003E2__current;
			}
		}

		object IEnumerator.Current
		{
			[DebuggerHidden]
			get
			{
				return _003C_003E2__current;
			}
		}

		[DebuggerHidden]
		public _003CRows_003Ed__9(int _003C_003E1__state)
		{
			this._003C_003E1__state = _003C_003E1__state;
			_003C_003El__initialThreadId = Environment.CurrentManagedThreadId;
		}

		[DebuggerHidden]
		void IDisposable.Dispose()
		{
			int num = _003C_003E1__state;
			if (num == -3 || num == 1)
			{
				try
				{
				}
				finally
				{
					_003C_003Em__Finally1();
				}
			}
			_003C_003E7__wrap1 = null;
			_003C_003E1__state = -2;
		}

		private bool MoveNext()
		{
			try
			{
				switch (_003C_003E1__state)
				{
				default:
					return false;
				case 0:
					_003C_003E1__state = -1;
					_003C_003E7__wrap1 = pattern.Matches(CommentPattern.Replace(text, "")).GetEnumerator();
					_003C_003E1__state = -3;
					break;
				case 1:
					_003C_003E1__state = -3;
					break;
				}
				if (_003C_003E7__wrap1.MoveNext())
				{
					Match match = (Match)_003C_003E7__wrap1.Current;
					Dictionary<string, int> dictionary = new Dictionary<string, int>(StringComparer.Ordinal);
					foreach (Match item in AttributePattern.Matches(match.Groups[1].Value))
					{
						dictionary[item.Groups[1].Value] = int.Parse(item.Groups[2].Value, CultureInfo.InvariantCulture);
					}
					_003C_003E2__current = dictionary;
					_003C_003E1__state = 1;
					return true;
				}
				_003C_003Em__Finally1();
				_003C_003E7__wrap1 = null;
				return false;
			}
			catch
			{
				//try-fault
				((IDisposable)this).Dispose();
				throw;
			}
		}

		bool IEnumerator.MoveNext()
		{
			//ILSpy generated this explicit interface implementation from .override directive in MoveNext
			return this.MoveNext();
		}

		private void _003C_003Em__Finally1()
		{
			_003C_003E1__state = -1;
			if (_003C_003E7__wrap1 is IDisposable disposable)
			{
				disposable.Dispose();
			}
		}

		[DebuggerHidden]
		void IEnumerator.Reset()
		{
			throw new NotSupportedException();
		}

		[DebuggerHidden]
		IEnumerator<Dictionary<string, int>> IEnumerable<Dictionary<string, int>>.GetEnumerator()
		{
			_003CRows_003Ed__9 _003CRows_003Ed__;
			if (_003C_003E1__state == -2 && _003C_003El__initialThreadId == Environment.CurrentManagedThreadId)
			{
				_003C_003E1__state = 0;
				_003CRows_003Ed__ = this;
			}
			else
			{
				_003CRows_003Ed__ = new _003CRows_003Ed__9(0);
			}
			_003CRows_003Ed__.pattern = _003C_003E3__pattern;
			_003CRows_003Ed__.text = _003C_003E3__text;
			return _003CRows_003Ed__;
		}

		[DebuggerHidden]
		IEnumerator IEnumerable.GetEnumerator()
		{
			return ((IEnumerable<Dictionary<string, int>>)this).GetEnumerator();
		}
	}

	private static readonly Regex CommentPattern = new Regex("<!--.*?-->", RegexOptions.Singleline | RegexOptions.CultureInvariant);

	private static readonly Regex RowPattern = new Regex("<Disassemble\\s([^>]*?)/>", RegexOptions.CultureInvariant);

	private static readonly Regex RecipePattern = new Regex("<MakeItem\\s([^>]*?)/>", RegexOptions.CultureInvariant);

	private static readonly Regex AttributePattern = new Regex("(\\w+)\\s*=\\s*\"(\\d+)\"", RegexOptions.CultureInvariant);

	public static IReadOnlyList<DecomposeReward> TryLoad()
	{
		return TryLoad(Parse);
	}

	public static IReadOnlyList<DevelopRecipe> TryLoadRecipes()
	{
		return TryLoad(ParseRecipes);
	}

	private static IReadOnlyList<T> TryLoad<T>(Func<string, IReadOnlyList<T>> parse)
	{
		string text = Environment.GetEnvironmentVariable("RAKION_ITEMS925") ?? "";
		if (text.Length == 0)
		{
			return Array.Empty<T>();
		}
		string text2 = Path.Combine(Path.GetDirectoryName(text) ?? "", "xml", "itemcreatueremakedisassemble", "itemcreatueremakedisassemble.xml");
		if (!File.Exists(text2))
		{
			return Array.Empty<T>();
		}
		try
		{
			return parse(Encoding.Latin1.GetString(File.ReadAllBytes(text2)));
		}
		catch (Exception ex) when (((ex is IOException || ex is FormatException || ex is OverflowException) ? 1 : 0) != 0)
		{
			Log.Warn("decompose", "itemcreatueremakedisassemble.xml no usable ({0}): {1}", text2, ex.Message);
			return Array.Empty<T>();
		}
	}

	public static IReadOnlyList<DecomposeReward> Parse(string text)
	{
		List<DecomposeReward> list = new List<DecomposeReward>();
		foreach (Dictionary<string, int> item in Rows(RowPattern, text))
		{
			list.Add(new DecomposeReward(Amounts(item), item.GetValueOrDefault("Prob")));
		}
		return list;
	}

	public static IReadOnlyList<DevelopRecipe> ParseRecipes(string text)
	{
		List<DevelopRecipe> list = new List<DevelopRecipe>();
		foreach (Dictionary<string, int> item in Rows(RecipePattern, text))
		{
			list.Add(new DevelopRecipe(item.GetValueOrDefault("ItemID"), item.GetValueOrDefault("ItemLevel"), item.GetValueOrDefault("LimitTime"), Amounts(item)));
		}
		return list;
	}

	[IteratorStateMachine(typeof(_003CRows_003Ed__9))]
	private static IEnumerable<Dictionary<string, int>> Rows(Regex pattern, string text)
	{
		//yield-return decompiler failed: Unexpected instruction in Iterator.Dispose()
		return new _003CRows_003Ed__9(-2)
		{
			_003C_003E3__pattern = pattern,
			_003C_003E3__text = text
		};
	}

	private static int[] Amounts(Dictionary<string, int> values)
	{
		int[] array = new int[DecomposeRules.Materials.Length];
		for (int i = 0; i < array.Length; i++)
		{
			array[i] = values.GetValueOrDefault("Make" + DecomposeRules.Materials[i]);
		}
		return array;
	}
}
