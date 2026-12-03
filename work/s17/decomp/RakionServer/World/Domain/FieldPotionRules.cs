using System;

namespace RakionServer.World.Domain;

public static class FieldPotionRules
{
	public static bool IsPotionCell(int cell)
	{
		if (cell >= 17)
		{
			return cell <= 22;
		}
		return false;
	}

	public static bool CanUse(FieldPotionUseContext context)
	{
		if (InventoryEntitlementRules.IsPotionCellUnlocked(context.Cell, context.UnlockedSlots) && StorageEconomyRules.IsPotion(context.RequestedItemId) && context.EquippedItemId == context.RequestedItemId && context.Count > 0)
		{
			if (context.FieldMode != 0)
			{
				return !context.Used;
			}
			return true;
		}
		return false;
	}

	public static bool TryReserve(FieldPotionReservationState current, out FieldPotionReservationState next)
	{
		next = current;
		if (current.AvailableCount <= 0 || current.PendingCount < 0)
		{
			return false;
		}
		next = new FieldPotionReservationState(current.AvailableCount - 1, current.PendingCount + 1);
		return true;
	}

	public static FieldPotionReservationState Commit(FieldPotionReservationState current, int databaseRemaining)
	{
		int num = Math.Max(0, current.PendingCount - 1);
		return new FieldPotionReservationState(Math.Max(0, databaseRemaining - num), num);
	}

	public static FieldPotionReservationState Fail(FieldPotionReservationState current)
	{
		return current with
		{
			PendingCount = Math.Max(0, current.PendingCount - 1)
		};
	}
}
