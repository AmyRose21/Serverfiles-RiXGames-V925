namespace RakionServer.World.Database;

public sealed class ItemDef
{
	public int Id;

	public byte Type;

	public byte Class;

	public byte Level;

	public byte Shop;

	public int Gold;

	public int Cash;

	public int PurchaseQuantity = 1;

	public bool Renewable;

	public int PeriodMinutes;

	public int AutoPermanentDays;

	public byte PostType;

	public bool BulkPurchase;

	public byte ComposeGroup;

	public bool Extractable;

	public byte MaxEnchant;

	public bool Undissolvable;

	public byte EnchantTarget;

	public int EventPointPrice;

	public byte GoldDays;

	public byte CashDays;

	public byte EventDays;

	public int ClanPointPrice;

	public byte ClanDays;

	public bool Dyeable;

	public string Name = "";

	public int Hit1;

	public int Hit2;

	public int Hit3;

	public int Hit4;

	public int CHit;

	public int Ap;

	public int Hp;

	public int MaxCp;

	public int Power;

	public bool Enchantable => MaxEnchant != 0;
}
