namespace RakionServer.World.Domain;

public readonly record struct ClanEmblem(byte Background, byte Ribbon, byte Pattern)
{
	public bool IsEmpty
	{
		get
		{
			if (Background == 0 && Ribbon == 0)
			{
				return Pattern == 0;
			}
			return false;
		}
	}

	public bool IsDrawable
	{
		get
		{
			byte background;
			if (Ribbon != 0 || Pattern != 0)
			{
				background = Background;
				if (background >= 1 && background <= 50)
				{
					background = Ribbon;
					if (background >= 1 && background <= 50)
					{
						background = Pattern;
						if (background >= 1)
						{
							return background <= 50;
						}
						return false;
					}
				}
				return false;
			}
			background = Background;
			if (background >= 1)
			{
				return background <= 5;
			}
			return false;
		}
	}

	private const int LayerCount = 50;

	private const int RareSingleCount = 5;
}
