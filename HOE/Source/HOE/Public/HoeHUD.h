#pragma once

#include "Fonts/SlateFontInfo.h"
#include "GameFramework/HUD.h"
#include "HoeHUD.generated.h"

class AHoeDistrictMap;
class AHoeCharacter;
class AHOERailTurntablePrototype;
class AHOERailVehiclePrototype;
class AHoeInteractable;
class AHoeTrainMap;
class AHoeTicketOffice;
class SHoeBook;
class SHoeDesk;
class SHoeMap;
class SWidget;
enum class EHoeBookPage : uint8;
class UFont;
class UHoeCombatComponent;
class UHoeHealthComponent;
class UHoeStaminaComponent;

/**
 * Экран игрока (docs/40): здоровье, стамина, оружие, задание, тревоги, подсказка у предмета и название района.
 * F1 открывает «Дорожную книгу», I сумку, M карту материка, F2 показывает прежние отладочные строки.
 * Рисуется локально на каждом клиенте из реплицированных значений — сеть-совместим.
 */
UCLASS()
class HOE_API AHoeHUD : public AHUD
{
	GENERATED_BODY()

public:
	AHoeHUD();

	virtual void DrawHUD() override;

	/** Открыть страницу стойки. false: у стойки нет страницы, она срабатывает сразу. */
	bool OpenStand(AHoeInteractable& Stand);
    bool OpenRailConsole(AHOERailTurntablePrototype* Table);

	void OpenBook(EHoeBookPage Page);
	void CloseBook();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void ToggleBook();
	void ToggleMap();
	void ToggleBag();
	/** Сумка, верстак или операционная: открыта бывает одна. */
	void OpenDesk(const TSharedRef<SHoeDesk>& Window);
	void CloseDesk();
	/** Разговор: собеседник крупно, свой персонаж не заслоняет его. */
	void StartTalkView(const AHoeCharacter& Character, AActor& Person);
	void StopTalkView();

	UPROPERTY(Transient)
	TObjectPtr<class ACameraActor> TalkCamera;

	/** Персонаж, которому можно показать окно, или nullptr. */
	AHoeCharacter* GetWindowOwner() const;
	/** WallMap: карта путей в вагоне, по ней выбирают станцию. Sheet: лист, который не меняется по месту игрока. Без них обычная карта. */
	void OpenMap(const AHoeTrainMap* WallMap = nullptr, const AHoeDistrictMap* Sheet = nullptr, const AHoeTicketOffice* TicketOffice = nullptr);
	void CloseMap();
	void ToggleDebugLines();

	void DrawPlayerHud(AHoeCharacter& Character);
    void DrawNarrowRailHud(AHoeCharacter& Character,const AHOERailVehiclePrototype& Rail);
    void DrawRailContext(AHoeCharacter& Character);
    double NextRailContextRefresh=0.;
    FString RailContextHint;
	void DrawDebugLines(APawn& Pawn);
	void DrawCrosshair(const APawn& Pawn);
	void DrawHookMark(const class AHoeCharacter& Character, float X, float Y);

	/** Размеры даны для экрана высотой 1080. Align: 0 слева, 0.5 по центру, 1 справа от X. Возвращает высоту текста. */
	float DrawLabel(const FString& Text, int32 Size, float X, float Y, const FLinearColor& Color, float Align = 0.0f, float WrapWidth = 0.0f);
	float GetUiScale() const;
	float GetAnchoredX(float X, float Align) const;
	FSlateFontInfo GetLabelFont(int32 Size) const;
	TArray<FString> WrapLabel(const FString& Text, int32 Size, float WrapWidth) const;
	FVector2D MeasureLabel(const FString& Text, int32 Size, float WrapWidth = 0.0f) const;

	/** Картинка из HoeUiArt; X и Y задают левый верхний угол, Align говорит, к какому краю экрана она прижата. */
	void DrawArt(const TCHAR* Name, float X, float Y, float Width, float Height, float Align, float Alpha = 1.0f, float Rotation = 0.0f,
		const FBox2D& Uv = FBox2D(FVector2D(0.0, 0.0), FVector2D(1.0, 1.0)));
	void DrawPlate(const TCHAR* Name, float X, float Y, float Width, float Align);
	void DrawGauge(const TCHAR* Dial, float X, float Y, float Size, float Ratio, float Align);

	UPROPERTY()
	TObjectPtr<UFont> LabelFont;

	/** Малая карта в правом верхнем углу: север сверху; поезд, ближняя станция и своя метка за краем ложатся на обод. */
	void DrawMinimap(const APawn& Pawn);
	const AHoeDistrictMap* FindDistrictMap();

	/** Показать окно поверх игры и отдать ему клавиатуру и мышь. */
	void ShowWindow(const TSharedRef<SWidget>& Window);
	void HideWindow(const TSharedRef<SWidget>& Window);

	TSharedPtr<SHoeBook> Book;
	TSharedPtr<SHoeMap> MapWindow;
	TSharedPtr<SHoeDesk> Desk;
	TSharedRef<TOptional<FVector2D>> MapGoal = MakeShared<TOptional<FVector2D>>();
	double MinimapReachCm = 120000.0;
	bool bDebugLines = false;
	bool bBookHintDone = false;
	TWeakObjectPtr<AHoeInteractable> NearbyTarget;
	double NextTargetCheck = 0.0;

	/** Название района при входе в него (docs/41 §5.2). */
	void DrawDistrictTitle(const APawn& Pawn);

	TWeakObjectPtr<const AHoeDistrictMap> DistrictMap;
	int32 CurrentDistrict = INDEX_NONE;
	double DistrictShownAt = 0.0;
	double NextDistrictCheck = 0.0;

	void DrawBar(float X, float Y, float Width, float Height, float Ratio, const FLinearColor& Fill, const FLinearColor& Background);
};
