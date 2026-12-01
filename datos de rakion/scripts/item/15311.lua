Melee15311 =
{
	-- 컨피그 값 셋팅
	Config = 
	{ 
		Name = "BloodSucking",
		Type = "Sword",

		SuckingPercent		= 0.003,		-- 흡혈 퍼센트

		-- 소울 차지 셋팅
		Emit				= 1,		-- 개수
		LifeTime			= 5.0,		-- 라이프 타임
		TimebeforeCharge	= 0.5,		-- 혼이 최초 분산되는 시간
		ParticleSpeed		= 8.0,		-- 분산 될때의 속도
		Speed				= 15.0,		-- 다시 모일때의 속도
		Size				= { x=0.2, y=0.2, z=0.1},

		SoulTexture			= "TexturesSV\\Effects\\SoulCharge\\hp_soulcharge.tex",
		TrailTexture		= "TexturesSV\\Effects\\SoulCharge\\hp_soultrail.tex",

		BlendType			= PBT_ADDALPHA,
	}
}

Melee15312 =
{
	-- 컨피그 값 셋팅
	Config = 
	{ 
		Name = "BloodSucking",
		Type = "Sword",

		SuckingPercent		= 0.006,		-- 흡혈 퍼센트

		-- 소울 차지 셋팅
		Emit				= 1,		-- 개수
		LifeTime			= 5.0,		-- 라이프 타임
		TimebeforeCharge	= 0.5,		-- 혼이 최초 분산되는 시간
		ParticleSpeed		= 8.0,		-- 분산 될때의 속도
		Speed				= 15.0,		-- 다시 모일때의 속도
		Size				= { x=0.2, y=0.2, z=0.1},

		SoulTexture			= "TexturesSV\\Effects\\SoulCharge\\hp_soulcharge.tex",
		TrailTexture		= "TexturesSV\\Effects\\SoulCharge\\hp_soultrail.tex",

		BlendType			= PBT_ADDALPHA,
	}
}

Melee15313 =
{
	-- 컨피그 값 셋팅
	Config = 
	{ 
		Name = "BloodSucking",
		Type = "Sword",

		SuckingPercent		= 0.009,		-- 흡혈 퍼센트

		-- 소울 차지 셋팅
		Emit				= 1,		-- 개수
		LifeTime			= 5.0,		-- 라이프 타임
		TimebeforeCharge	= 0.5,		-- 혼이 최초 분산되는 시간
		ParticleSpeed		= 8.0,		-- 분산 될때의 속도
		Speed				= 15.0,		-- 다시 모일때의 속도
		Size				= { x=0.2, y=0.2, z=0.1},

		SoulTexture			= "TexturesSV\\Effects\\SoulCharge\\hp_soulcharge.tex",
		TrailTexture		= "TexturesSV\\Effects\\SoulCharge\\hp_soultrail.tex",

		BlendType			= PBT_ADDALPHA,
	}
}

Melee15314 =
{
	-- 컨피그 값 셋팅
	Config = 
	{ 
		Name = "BloodSucking",
		Type = "Sword",

		SuckingPercent		= 0.012,		-- 흡혈 퍼센트

		-- 소울 차지 셋팅
		Emit				= 1,		-- 개수
		LifeTime			= 5.0,		-- 라이프 타임
		TimebeforeCharge	= 0.5,		-- 혼이 최초 분산되는 시간
		ParticleSpeed		= 8.0,		-- 분산 될때의 속도
		Speed				= 15.0,		-- 다시 모일때의 속도
		Size				= { x=0.2, y=0.2, z=0.1},

		SoulTexture			= "TexturesSV\\Effects\\SoulCharge\\hp_soulcharge.tex",
		TrailTexture		= "TexturesSV\\Effects\\SoulCharge\\hp_soultrail.tex",

		BlendType			= PBT_ADDALPHA,
	}
}

Melee15315 =
{
	-- 컨피그 값 셋팅
	Config = 
	{ 
		Name = "BloodSucking",
		Type = "Sword",

		SuckingPercent		= 0.015,		-- 흡혈 퍼센트

		-- 소울 차지 셋팅
		Emit				= 1,		-- 개수
		LifeTime			= 5.0,		-- 라이프 타임
		TimebeforeCharge	= 0.5,		-- 혼이 최초 분산되는 시간
		ParticleSpeed		= 8.0,		-- 분산 될때의 속도
		Speed				= 15.0,		-- 다시 모일때의 속도
		Size				= { x=0.2, y=0.2, z=0.1},

		SoulTexture			= "TexturesSV\\Effects\\SoulCharge\\hp_soulcharge.tex",
		TrailTexture		= "TexturesSV\\Effects\\SoulCharge\\hp_soultrail.tex",

		BlendType			= PBT_ADDALPHA,
	}
}


-- 보조 무기도 똑같이 셋팅
Distance = Melee;

-- 흡혈 기능 생성!
pPlayerWeapon:CreateBloodSucking();