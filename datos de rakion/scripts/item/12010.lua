--' AP포션
function checkPotion()
	--' AP가 가득 차 있는 경우 발동되지 않음
	if pLocalPlayer:GetAP() == pLocalPlayer:GetMaxAP() then
		return false
	end
	return true
end

function usePotion()
	--' 맥스 값의 20%를 채운다.
    pLocalPlayer:AddAP(pLocalPlayer:GetMaxAP() * 0.2);

	--' 다른 플레이어들에게 나의 AP값을 업데이트 한다.
    pLocalPlayer:Send_HP_AP();

	--' 이펙트(나중에 바뀔 수 있음)
	pLocalPlayer:UseAPPotion();
end