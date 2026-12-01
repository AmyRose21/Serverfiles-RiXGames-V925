--' 투명포션

function checkPotion()
	return pLocalPlayer:IsTransparentPotion();
end

function usePotion()
	pLocalPlayer:UseTransparentPotion();
	pLocalPlayer:UseScouterPotion();
end