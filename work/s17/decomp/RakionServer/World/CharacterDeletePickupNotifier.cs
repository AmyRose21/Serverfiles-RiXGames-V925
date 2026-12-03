using System;
using System.IO;
using System.Net.Mail;
using System.Threading.Tasks;
using RakionServer.Common;
using RakionServer.World.Database;

namespace RakionServer.World;

public sealed class CharacterDeletePickupNotifier : ICharacterDeleteNotifier
{
	private readonly WorldConfig.CharacterDeleteConfig _config;

	public CharacterDeletePickupNotifier(WorldConfig.CharacterDeleteConfig config)
	{
		_config = config;
	}

	public async Task<bool> SendAsync(CharacterDeleteOutcome outcome)
	{
		if (!_config.Enabled || string.IsNullOrWhiteSpace(_config.PickupFolder))
		{
			Log.Error("character", "pickup de delete key no configurado para cuenta {0}", outcome.AccountName);
			return false;
		}
		try
		{
			Directory.CreateDirectory(_config.PickupFolder);
			string format = await LoadBodyTemplateAsync();
			using MailMessage message = new MailMessage(new MailAddress(_config.Sender), new MailAddress(outcome.Email))
			{
				Subject = _config.Subject,
				Body = string.Format(format, outcome.DeleteKey, outcome.CharacterName),
				IsBodyHtml = false
			};
			using SmtpClient client = new SmtpClient
			{
				DeliveryMethod = SmtpDeliveryMethod.SpecifiedPickupDirectory,
				PickupDirectoryLocation = _config.PickupFolder
			};
			await client.SendMailAsync(message);
			Log.Ok("character", "delete key emitida para cuenta {0}, char {1}", outcome.AccountName, outcome.CharacterName);
			return true;
		}
		catch (Exception ex)
		{
			Log.Error("character", "error al emitir delete key para cuenta {0}: {1}", outcome.AccountName, ex.Message);
			return false;
		}
	}

	private async Task<string> LoadBodyTemplateAsync()
	{
		if (string.IsNullOrWhiteSpace(_config.BodyFileName))
		{
			return "Rakion character delete key: {0}";
		}
		string text = _config.BodyFileName;
		if (!Path.IsPathRooted(text))
		{
			text = Path.Combine(_config.BaseDirectory, text);
		}
		if (!File.Exists(text))
		{
			throw new FileNotFoundException("No encontramos la plantilla de la clave de eliminación.", text);
		}
		string text2 = await File.ReadAllTextAsync(text);
		return string.IsNullOrWhiteSpace(text2) ? "Rakion character delete key: {0}" : text2;
	}
}
