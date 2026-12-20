// HOE — Game Feature-плагин сезона S1 «Пепел» (Спринт 28 / F4.3, docs/16 §4).

using UnrealBuildTool;

public class HoeSeasonAshes : ModuleRules
{
	public HoeSeasonAshes(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "HOE" });

		// GameFeatures — UGameFeatureAction (регистрация провайдера сезона при активации); Json — снимок прогресса;
		// HTTP — только пути include: Weather/HoeWeatherDirector.h ядра подключает Interfaces/IHttpRequest.h.
		PublicDependencyModuleNames.AddRange(new string[] { "GameFeatures" });
		PrivateDependencyModuleNames.AddRange(new string[] { "ModularGameplay", "Json", "HTTP" });
	}
}
