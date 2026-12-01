
-- 메테오 어깨값옷
Config = 
{ 
	Name = "meteo_Shoulder",
	Type = "Shoulder",

	--초당 이밋 개수
	fEmitPerSec = 7.0,

	--초당 찍는 애니메이션 속도
	fAnimFPS = 8.0,

	vEmitterSize	= { x=0.2, y=0.1, z=0.05 },
	vEmitVel		= { x=0.0, y=0.0, z=0.0 },
	vSizeVar		= { x=0.2, y=0.3, z=0.2 },
	vAlphaVar		= { x=0.5, y=0.4, z=0.0 },
	vAngleVar		= { x=0.0, y=0.0, z=0.0 },

	strTexture = "TexturesSV\\Effects\\WeaponEffect\\meteo\\meteo01.tex",
	iBlendType = PBT_ADDALPHA,
}

DamageConfig = 
{
	--AttackPower
	AttackMin = 2,
	AttackMax = 4,
}