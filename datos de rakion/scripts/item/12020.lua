--' 스팀팩
function checkPotion()
	--' 현재 에너지가 맥스 값의 30% 이하인 경우 발동되지 않는다.
	if pLocalPlayer:GetHP() <= pLocalPlayer:GetMaxHP() * 0.3 then
		return false
	end
	return true
end

function usePotion()
	--' 현재 에너지에서 맥스 값의 30%에 해당하는 값을 뺀다
    pLocalPlayer:ReduceHP(pLocalPlayer:GetMaxHP() * 0.3);

	--' 다른 플레이어들에게 나의 HP값을 업데이트 한다.
    pLocalPlayer:Send_HP_AP();

	--' 이펙트(나중에 바뀔 수 있음)
	pLocalPlayer:UseSteamPotion();
end