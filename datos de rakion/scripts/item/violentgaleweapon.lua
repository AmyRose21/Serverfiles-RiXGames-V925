-- 광풍 무기
Config = 
{ 
	Name = "ViolentgaleWeapon",
	Type = "Weapon",
	
	-- 위치 보정
	vPosVar		= { x=0.2, y=0.3, z=0.05 },

	-- 각도 보정
	vAngleVar	= { x=100.0, y=200.0, z=100.0 },

	-- 사이즈 조정
	vSizeVar	= { x=0.2, y=0.3, z=0.05 },

	-- 알파값 조정..이건 좀 수정이 필요하겠네 ㅎ 브레즈햄으로 X->Z 순서로 움직여야함
	vAlphaVar	= { x=0.5, y=0.4, z=0.0 },

	strTexture = "TexturesSV\\Effects\\WeaponEffect\\meteo\\meteo.tex",
	iBlendType = PBT_ADDALPHA,
}

DamageConfig = 
{
	-- 밑에 데미지가 적용되는 확률
	ChaosPercent = 10,

	-- 상대가 카오스 상태면, 더 많은 피해를 입힌다.
	ChaosWeakDamage	= 3,

	-- 상대방에 카오스 포인트를 박살내는 개수
	ChaosPointDecrease = 1,
}