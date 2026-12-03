using RakionServer.World.Network;

namespace RakionServer.World.Domain;

public sealed class PlayerRec
{
	public ClientSession? Session;

	public byte State;

	public byte WeaponState = 1;

	public bool Dead;

	public byte RoundScore;

	public byte CounterA;

	public byte CounterB;

	public uint ResultPoints;

	public byte VoteState;

	public byte Cause;

	public bool UsesTunneling;

	public BotPlayer? Bot;

	public BotVector Position;

	public float Heading;

	public EquipmentCombatBonus Equipment = EquipmentCombatBonus.None;

	public byte[]? InitialMovement;

	public bool Zombie;

	public bool JoinedInProgress;

	public byte ZombieRoundsWon;

	public byte ZombieRoundsLost;

	public int Slot;

	public bool Observer;

	public bool ObserverSeatWasClosed;

	public bool LobbyReady => State == 2;

	public PlayerCombatState Combat { get; } = new PlayerCombatState();


	public PlayerCombatVitals Vitals { get; } = new PlayerCombatVitals();


	public byte Team => (Slot >= 10) ? ((byte)1) : ((byte)0);

	public bool IsBot => Bot != null;

	public bool Occupied
	{
		get
		{
			if (State != 0)
			{
				return State != 5;
			}
			return false;
		}
	}

	public bool Participant
	{
		get
		{
			if (Occupied)
			{
				return !Observer;
			}
			return false;
		}
	}

	public bool Playing
	{
		get
		{
			if (State == 4)
			{
				return !Observer;
			}
			return false;
		}
	}

	public bool InMatch => State == 4;

	public bool Ready
	{
		get
		{
			if (State == 3)
			{
				return !Observer;
			}
			return false;
		}
	}
}
