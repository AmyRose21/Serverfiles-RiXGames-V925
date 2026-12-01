--' 공포포션(골드)
function checkPotion()
	--' 잡혔거나 잡고 있다면 공포 포션을 사용하지 않는다.
	if pLocalPlayer:IsHoldAttack() == 0 then
		return 1;
	end

	return 0;
end

function usePotion()
	pLocalPlayer:UseHorroPotion2();
end