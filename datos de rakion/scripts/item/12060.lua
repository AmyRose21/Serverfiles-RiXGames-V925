--' 카오스
function checkPotion()
	--' 카오스 포인트를 올릴 수 있는지 검사한다.
	return pLocalPlayer:IsChargeChaosPoint();
end

function usePotion()
	--' 카오스 포인트를 1칸 채운다. (1은 반칸. 2는 한칸)
	pLocalPlayer:UseChaosPotion(2);
end