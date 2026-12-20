#pragma once

#include "CoreMinimal.h"

class UMaterialInterface;
class UMeshComponent;
class UWorld;

/**
 * Канонические палитровые выкраски по «Правилу трёх слоёв» (docs/03 §2, §5, §8)
 * и 5 производственным трим-листам (docs/13 §3.4, §5, §6).
 */
enum class EHoePaletteSwatch : uint8
{
	// --- Слой 1: Средневековье / Человеческая база (docs/03 §2.1, docs/13 §3.1-3.4) ---
	Fieldstone,          // MI_Stone_Fieldstone — мокрый валун на известковом растворе (перрон, фундаменты, вехи)
	TarredTimber,        // MI_Timber_Tarred — смолёный тёс и брус-фахверк (навесы, избы бора, шпалы, вагоны)
	KilnBrick,           // MI_Brick_Kiln — тёмный печной кирпич-жжёнка (смолокурни, горн верстака, таверна)
	WaxedCanvas,         // Вощёный холст и рабочая кожа резонатора (плащи, переходы-суфле)

	// --- Слой 2: Пар и латунь — тёплое приручённое (docs/03 §2.2, docs/13 §5) ---
	WornBrass,           // MI_Brass_Worn — тёплая ношеная латунь (опоры станции, кассы, россыпь лома, импланты)
	BrassPatina,         // MI_Brass_Patina — окисленная медь/патина (телеграф, лазарет, щитоносец)
	RailSteel,           // MI_Rail_Steel — воронёная рельсовая сталь и чугун (рельсы, скотосбрасыватель, наковальня)
	WarmLanternGlow,     // Тёплый янтарный огонь окон/фонарей (строго без холодных примесей — закон контраста docs/03 §2)

	// --- Слой 3: Жилы и Наследие — холодное чужое (docs/03 §2.3, §8) ---
	VeinFlesh,           // MI_Vein_Flesh — антрацитовая органика Жил (корни, пьедесталы аномалий, ходоки)
	ShrineBlackMetal,    // MI_Shrine_BlackMetal — «выросший» чёрный металл вершины Капища (ref-01, docs/13 §13)
	ColdVeinPulse,       // Холодное циан-свечение живой Жилы и «Явлений»
	CorruptedViolet,     // Глубокий фиолетово-циан излом Шва / высокий Тлен

	// --- Клейма биома «Пепельный бор» и угроз (docs/13 §6, docs/12 §1.2) ---
	AshwoodLarchFoliage, // MI_Ashwood_LarchFoliage — ржаво-оранжевая неопадающая хвоя лиственниц бора
	ShrineLakeWater,     // Тёмное водное зеркало Капища-озера
	EnemyPressurer       // Тёмно-багровая угроза наседающего врага (читаемость класса угрозы до контакта)
};

/**
 * Единый материально-палитровый контур вертикал-слайса (спринт 16):
 * 1) если в проекте сгенерирован ассет `/Game/HOE/Art/Environment/Ashwood/Materials/MI_*`
 *    через `tools/ue-editor/hoe_editor_pipeline.py` — автоматически подхватывает его;
 * 2) иначе кэширует по одному общему `UMaterialInstanceDynamic` на мир (`BasicShapeMaterial`,
 *    параметры `Color` + `Roughness`), сохраняя батчинг ISM и нулевой оверхед на dedicated-сервере.
 */
class HOE_API FHoePaletteHelper
{
public:
	static void ApplySwatch(UMeshComponent* MeshComp, EHoePaletteSwatch Swatch);
	static void ApplyCustomColor(UMeshComponent* MeshComp, const FLinearColor& Color, float Roughness = 0.65f);

	static UMaterialInterface* ResolveSwatchMaterial(UWorld* World, EHoePaletteSwatch Swatch);
	static void GetSwatchParams(EHoePaletteSwatch Swatch, FLinearColor& OutColor, float& OutRoughness, const TCHAR*& OutAssetName);
};
