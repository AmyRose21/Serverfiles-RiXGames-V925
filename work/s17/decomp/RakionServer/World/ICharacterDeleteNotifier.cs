using System.Threading.Tasks;
using RakionServer.World.Database;

namespace RakionServer.World;

public interface ICharacterDeleteNotifier
{
	Task<bool> SendAsync(CharacterDeleteOutcome outcome);
}
