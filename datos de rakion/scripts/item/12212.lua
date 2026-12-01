--' 실버포션(올림픽)
function checkPotion()
		--' 현재 에너지가 맥스 값의 30% 이하인 경우 발동되지 않는다.
	if pLocalPlayer:GetHP() <= pLocalPlayer:GetMaxHP() * 0.3 then
		return false
	end
	return true
end

function usePotion()

	pLocalPlayer:UseSilverPotion();
end