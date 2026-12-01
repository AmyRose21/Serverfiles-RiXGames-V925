
-- 저주 손목갑옷
Config = 
{ 
	Name = "Cures",
	Type = "Wrist",

	--초당 이밋 개수
	fEmitPerSec = 7.0,

	--초당 찍는 애니메이션 속도
	fAnimFPS = 8.0,

	vEmitterSize	= { x=0.15, y=0.05, z=0.01 },
	vEmitVel		= { x=0.0, y=0.8, z=0.0 },
	vSizeVar		= { x=0.3, y=0.4, z=0.1 },
	vAlphaVar		= { x=0.5, y=0.4, z=0.0 },
	vAngleVar		= { x=100.0, y=200.0, z=100.0 },

	strTexture = "TexturesSV\\Effects\\WeaponEffect\\curse\\curse.tex",
	iBlendType = PBT_MULTIPLY,
}

DamageConfig = 
{
	--AttackPower
	AttackMin = 2,
	AttackMax = 4,
}