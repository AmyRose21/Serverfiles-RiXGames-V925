--' CP 포션
function checkPotion()
	--' 에너지가 가득 차 있는 경우 발동되지 않음
	if pLocalPlayer:GetCP() == pLocalPlayer:GetMaxCP() then
		return false
	end
	return true
end

function usePotion()
	--' 맥스 값의 20%를 채운다.
	
    	pLocalPlayer:AddCP(math.floor(pLocalPlayer:GetMaxCP() * 0.3));

	--' 이펙트(나중에 바뀔 수 있음)
	pLocalPlayer:UseCPPotion();
end