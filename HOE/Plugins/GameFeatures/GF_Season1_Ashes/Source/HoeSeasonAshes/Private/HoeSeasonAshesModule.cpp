#include "HoeSeasonAshesProvider.h"
#include "LiveOps/HoeSeasonSubsystem.h"

#include "Modules/ModuleManager.h"

/** Модуль Game Feature-плагина GF_Season1_Ashes (Спринт 28 / F4.3). */
class FHoeSeasonAshesModule final : public IModuleInterface
{
public:
	virtual void StartupModule() override
	{
		// Регистрация провайдера — только через UHoeGameFeatureAction_RegisterSeason при активации Game Feature:
		// загруженный, но не активный плагин не должен включать сезон.
	}

	virtual void ShutdownModule() override
	{
		// Страховка: ядро держит сырой указатель на провайдера — снять его до выгрузки DLL плагина.
		UHoeSeasonSubsystem::ForgetProvider(&FHoeSeasonAshesProvider::Get());
	}
};

IMPLEMENT_MODULE(FHoeSeasonAshesModule, HoeSeasonAshes)
