#include "HoeHUD.h"
#include "Components/HoeCombatComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeStaminaComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Weather/HoeWeatherDirector.h"

#include "Engine/Canvas.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"

namespace
{
	const TCHAR* StateToString(EHoeCombatState State)
	{
		switch (State)
		{
			case EHoeCombatState::Idle:     return TEXT("Свободен");
			case EHoeCombatState::WindUp:   return TEXT("Замах");
			case EHoeCombatState::Active:   return TEXT("Удар");
			case EHoeCombatState::Recovery: return TEXT("Возврат");
			case EHoeCombatState::Blocking: return TEXT("Блок");
			case EHoeCombatState::Parrying: return TEXT("ПАРИРОВАНИЕ");
			case EHoeCombatState::Dodging:  return TEXT("Рывок");
			default:                        return TEXT("—");
		}
	}
}

void AHoeHUD::DrawHUD()
{
	Super::DrawHUD();

	// NB: GetOwningPlayerPawn не существует — канонический путь у AHUD это GetOwningPawn() (docs UE 5.8 AHUD).
	const APawn* Pawn = GetOwningPawn();
	if (!Pawn || !Canvas)
	{
		return;
	}

	const UHoeHealthComponent* Health = Pawn->FindComponentByClass<UHoeHealthComponent>();
	const UHoeStaminaComponent* Stamina = Pawn->FindComponentByClass<UHoeStaminaComponent>();
	const UHoeCombatComponent* Combat = Pawn->FindComponentByClass<UHoeCombatComponent>();

	constexpr float Margin = 20.0f;
	constexpr float BarWidth = 320.0f;
	constexpr float BarHeight = 18.0f;
	constexpr float BarGap = 6.0f;

	float Y = Margin;

	if (Health)
	{
		const float Ratio = Health->GetMax() > 0.0f ? Health->GetCurrent() / Health->GetMax() : 0.0f;
		DrawBar(Margin, Y, BarWidth, BarHeight, Ratio, FLinearColor(0.15f, 0.85f, 0.20f, 0.9f), FLinearColor(0.0f, 0.0f, 0.0f, 0.55f));
		DrawText(FString::Printf(TEXT("HP %.0f/%.0f"), Health->GetCurrent(), Health->GetMax()), FLinearColor::White, Margin + 8.0f, Y + 2.0f);
		Y += BarHeight + BarGap;
	}

	if (Stamina)
	{
		const float Ratio = Stamina->GetMax() > 0.0f ? Stamina->GetCurrent() / Stamina->GetMax() : 0.0f;
		DrawBar(Margin, Y, BarWidth, BarHeight, Ratio, FLinearColor(0.95f, 0.85f, 0.20f, 0.9f), FLinearColor(0.0f, 0.0f, 0.0f, 0.55f));
		DrawText(FString::Printf(TEXT("Стамина %.0f/%.0f"), Stamina->GetCurrent(), Stamina->GetMax()), FLinearColor::White, Margin + 8.0f, Y + 2.0f);
		Y += BarHeight + BarGap;
	}

	if (Combat)
	{
		const EHoeCombatState State = Combat->GetState();
		FLinearColor StateColor = FLinearColor::White;
		if (State == EHoeCombatState::Blocking) { StateColor = FLinearColor(0.75f, 0.75f, 0.75f); }
		else if (State == EHoeCombatState::Parrying) { StateColor = FLinearColor(1.0f, 0.9f, 0.2f); }
		else if (State == EHoeCombatState::Dodging) { StateColor = FLinearColor(0.2f, 0.9f, 0.9f); }

		DrawText(FString::Printf(TEXT("Состояние: %s"), StateToString(State)), StateColor, Margin, Y + 2.0f);
	}

	// Резонанс-погода (спринт 6): текущее состояние зоны.
	if (const AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(UGameplayStatics::GetActorOfClass(GetWorld(), AHoeWeatherDirector::StaticClass())))
	{
		const EHoeResonanceState Resonance = Weather->GetState();
		FLinearColor WeatherColor = FLinearColor::White;
		if (Resonance == EHoeResonanceState::Alarm) { WeatherColor = FLinearColor(1.0f, 0.55f, 0.1f); }
		else if (Resonance == EHoeResonanceState::Manifest) { WeatherColor = FLinearColor(0.6f, 0.4f, 0.95f); }

		DrawText(FString::Printf(TEXT("Резонанс: %s"), AHoeWeatherDirector::GetStateName(Resonance)), WeatherColor, Margin, Y + 26.0f);
	}

	// Крафт (спринт 8): ресурсы инвентаря.
	if (const UHoeInventoryComponent* Inventory = Pawn->FindComponentByClass<UHoeInventoryComponent>())
	{
		DrawText(
			FString::Printf(TEXT("Латунь %d · жила %d · предметов %d"),
				Inventory->CountOf(FHoeCraftLibrary::BrassId()),
				Inventory->CountOf(FHoeCraftLibrary::VeinId()),
				Inventory->GetDistinctItemCount()),
			FLinearColor(0.85f, 0.75f, 0.45f), Margin, Y + 50.0f);
	}

	// Тлен-шкала (спринт 8): влияет на билд (цвет по порогу).
	if (const UHoeTaintComponent* Taint = Pawn->FindComponentByClass<UHoeTaintComponent>())
	{
		const int32 Value = Taint->GetTaint();
		FLinearColor TaintColor = FLinearColor::White;
		if (Value >= 75) { TaintColor = FLinearColor(0.9f, 0.2f, 0.2f); }
		else if (Value >= 50) { TaintColor = FLinearColor(0.7f, 0.3f, 0.8f); }
		else if (Value >= 25) { TaintColor = FLinearColor(0.9f, 0.6f, 0.2f); }

		DrawText(FString::Printf(TEXT("Тлен: %d/100"), Value), TaintColor, Margin, Y + 74.0f);
	}

	// Прицел-точка в центре экрана.
	const float CenterX = Canvas->SizeX * 0.5f;
	const float CenterY = Canvas->SizeY * 0.5f;
	DrawRect(FLinearColor(1.0f, 1.0f, 1.0f, 0.8f), CenterX - 2.0f, CenterY - 2.0f, 4.0f, 4.0f);
}

void AHoeHUD::DrawBar(float X, float Y, float Width, float Height, float Ratio, const FLinearColor& Fill, const FLinearColor& Background)
{
	DrawRect(Background, X, Y, Width, Height);
	DrawRect(Fill, X, Y, Width * FMath::Clamp(Ratio, 0.0f, 1.0f), Height);
}
