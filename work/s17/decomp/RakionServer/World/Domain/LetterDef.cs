namespace RakionServer.World.Domain;

public sealed record LetterDef(byte Id, int Deathmatch, int TeamDeath, int Golem, int Boss)
{
	public int WeightFor(byte mode)
	{
		return mode switch
		{
			2 => Deathmatch, 
			3 => TeamDeath, 
			1 => Golem, 
			4 => Boss, 
			_ => 0, 
		};
	}
}
