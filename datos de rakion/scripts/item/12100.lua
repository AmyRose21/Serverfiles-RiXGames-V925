
-- '각 날개마다 다르게 줄 수 있다. 편의를 위해서 상수를 씀.
LIFE_SEC = 8;

WingData = 
{
	-- Swordman = 
	{
		Path  = "ModelsSV\\players\\swordman\\standard\\05_item\\wing\\00\\Wing.SMC",
		Pos   = { x=-1.5, y=-0.41, z=0},
		Angle = { x=0, y=0, z=70},
		LifeSec = LIFE_SEC,
	},

	-- Battlebow = 
	{	
		Path  = "ModelsSV\\players\\battlebow\\standard\\05_item\\wing\\00\\Wing.SMC",
		Pos	  = { x=-1.35, y=-0.35, z=0},
		Angle = { x=0, y=0, z=70},
		LifeSec = LIFE_SEC,
	},

	-- Blacksmith = 
	{
		Path  = "ModelsSV\\players\\blacksmith\\standard\\05_item\\wing\\00\\Wing.SMC",
		Pos	  = { x=-1.55, y=-0.45, z=0},
		Angle = { x=0, y=0, z=72},
		LifeSec = LIFE_SEC,
	},

	-- Mage = 
	{
		Path  = "ModelsSV\\players\\mage\\standard\\05_item\\wing\\00\\Wing.SMC",
		Pos	  = { x=-0.8, y=-0.2, z=0},
		Angle = { x=0, y=0, z=70},
		LifeSec = LIFE_SEC,
	},

	-- Ninja = 
	{
		Path  = "ModelsSV\\players\\ninja\\standard\\05_item\\wing\\00\\Wing.SMC",
		Pos	  = { x=-1.4, y=-0.35, z=0},
		Angle = { x=0, y=0, z=70},
		LifeSec = LIFE_SEC,
	},
	-- Dualist = 
	{
		Path  = "ModelsSV\\players\\Dualist\\standard\\05_item\\wing\\00\\Wing.SMC",
		Pos	  = { x=-1.4, y=-0.35, z=0},
		Angle = { x=0, y=0, z=70},
		LifeSec = LIFE_SEC,
	}
}

--'날개 포션
function checkPotion()
	return not pLocalPlayer:IsWingPlay();
end

function usePotion()
	T = pLocalPlayer:GetCharaType()+1;

	pLocalPlayer:WingPos( WingData[T].Pos.x, WingData[T].Pos.y, WingData[T].Pos.z )
	pLocalPlayer:WingAnlge( WingData[T].Angle.x, WingData[T].Angle.y, WingData[T].Angle.z )

	--' 사용
	pLocalPlayer:UseWingPotion( WingData[T].Path, WingData[T].LifeSec );
end

