namespace RakionServer.World.Domain;

public readonly record struct LetterState(uint Points, uint Letters, ushort Word0, ushort Word1, ushort Word2)
{
	public ushort Word(int index)
	{
		return index switch
		{
			0 => Word0, 
			1 => Word1, 
			2 => Word2, 
			_ => 0, 
		};
	}

	public LetterState WithWord(int index, ushort count)
	{
		return index switch
		{
			0 => this with
			{
				Word0 = count
			}, 
			1 => this with
			{
				Word1 = count
			}, 
			2 => this with
			{
				Word2 = count
			}, 
			_ => this, 
		};
	}
}
