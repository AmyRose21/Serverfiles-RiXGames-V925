
-- 아쿠아 손목 갑옷
Config = 
{ 
	Name = "Aqua",
	Type = "Wrist",

	--초당 이밋 개수
	fEmitPerSec = 7.0,

	--초당 찍는 애니메이션 속도
	fAnimFPS = 8.0,

	vEmitterSize	= { x=0.2, y=0.1, z=0.05 },
	vEmitVel		= { x=0.0, y=0.8, z=0.0 },
	vSizeVar		= { x=0.18, y=0.28, z=0.01 },
	vAlphaVar		= { x=0.5, y=0.4, z=0.0 },
	vAngleVar		= { x=100.0, y=200.0, z=100.0 },

	strTexture = "TexturesSV\\Effects\\WeaponEffect\\Aqua\\Aqua.tex",
	iBlendType = PBT_ADDALPHA,
}

DamageConfig = 
{
	--AttackPower
	AttackMin = 2,
	AttackMax = 4,
}
