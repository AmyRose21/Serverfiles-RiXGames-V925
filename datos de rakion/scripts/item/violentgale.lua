-- 엘리멘탈 이팩트 생성!!
-- 광풍은 다른 생성 함수를 쓴다.
if pPlayerWeapon then
	pPlayerWeapon:CreateElemental_Violentgale();
end

-- 추가적인 데미지 계산
function AddDamage()
	--math.randomseed(os.time());
	local MaxPersent = 4;
	local MinPersent = 2;

	-- 랜덤의 범위를 구한다.
	local RandomRange = MaxPersent-MinPersent;	
	local nSourceValue = (math.random()%RandomRange) + MinPersent;

	Magnification = 1.0 + nSourceValue * 0.01;
	return Magnification;
end