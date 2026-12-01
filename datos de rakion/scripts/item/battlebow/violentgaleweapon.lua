Melee2053 =
{
	-- 메테오 주 무기
	Config = 
	{ 
		Name = "Violentgale",
		Type = "ChaosWeapon",
		LifeTime = 60*100,	-- 초 단위

		BoneStart = "Blade_Start",
		BoneEnd = "Blade_End",
		CaseBoneStart = "",
		CaseBoneEnd = "",

		-- 위치 보정(스칼라 값임)
		vPosVar		= 0.6,
		
		-- 각도 보정
		vAngleVar	= { x=100.0, y=200.0, z=100.0 },

		-- 사이즈 조정
		vSizeVar	= { x=0.8, y=0.8, z=0.8 },
		
		-- 알파값 조정..이건 좀 수정이 필요하겠네 ㅎ 브레즈햄으로 X->Z 순서로 움직여야함
		vAlphaVar	= { x=0.5, y=0.4, z=0.0 },

		strModel = "ModelsSV\\effects\\weapons\\violentgaleWeapon\\FireWhite.mdl",
		strTexture = "ModelsSV\\effects\\weapons\\violentgaleWeapon\\FireWhite.tex",
	},

	DamageConfig = 
	{
		-- 밑에 데미지가 적용되는 확률
		ChaosPercent = 10,

		-- 상대가 카오스 상태면, 더 많은 피해를 입힌다.
		ChaosWeakDamage	= 3,

		-- 상대방에 카오스 포인트를 박살내는 개수
		ChaosPointDecrease = 1,
	}
}

Distance2253 =
{
-- 메테오 보조 무기
	Config = 
	{ 
		Name = "Violentgale",
		Type = "ChaosWeapon",
		LifeTime = 60*100,	-- 초 단위

		BoneStart = "RangeBlade_Start",
		BoneEnd = "RangeBlade_End",
		CaseBoneStart = "Case_Bone01",
		CaseBoneEnd = "Case_Bone02",

		-- 위치 보정(스칼라 값임)
		vPosVar		= 0.6,
		
		-- 각도 보정
		vAngleVar	= { x=100.0, y=200.0, z=100.0 },

		-- 사이즈 조정
		vSizeVar	= { x=0.7, y=0.7, z=0.7 },
		
		-- 알파값 조정..이건 좀 수정이 필요하겠네 ㅎ 브레즈햄으로 X->Z 순서로 움직여야함
		vAlphaVar	= { x=0.5, y=0.4, z=0.0 },

		strModel = "ModelsSV\\effects\\weapons\\violentgaleWeapon\\FireWhite.mdl",
		strTexture = "ModelsSV\\effects\\weapons\\violentgaleWeapon\\FireWhite.tex",
	},

	DamageConfig = 
	{
		-- 밑에 데미지가 적용되는 확률
		ChaosPercent = 10,

		-- 상대가 카오스 상태면, 더 많은 피해를 입힌다.
		ChaosWeakDamage	= 3,

		-- 상대방에 카오스 포인트를 박살내는 개수
		ChaosPointDecrease = 1,
	}
}