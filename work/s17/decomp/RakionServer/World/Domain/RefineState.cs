namespace RakionServer.World.Domain;

public sealed record RefineState(int Points, int Rolls, int[] Materials)
{
	public static RefineState Empty => new RefineState(0, 0, new int[DecomposeRules.Materials.Length]);
}
