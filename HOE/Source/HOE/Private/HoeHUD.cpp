#include "HoeHUD.h"
#include "LiveOps/HoeSeasonSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeCombatComponent.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeMetricsLogger.h"
#include "Components/HoeHookComponent.h"
#include "Components/HoeResonanceToolComponent.h"
#include "Components/HoeStaminaComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "PvP/HoePvpTerritoryComponent.h"
#include "Settings/HoeCombatSettings.h"
#include "Train/HoeVwsCompartmentComponent.h"
#include "Weather/HoeManifestationSite.h"
#include "Weather/HoeWeatherDirector.h"
#include "World/HoeBiomeManager.h"
#include "Contracts/HoeContractLibrary.h"
#include "Interaction/HoeInteractable.h"
#include "Interaction/HoeInteractableRegistry.h"
#include "UI/HoeUiArt.h"
#include "UI/SHoeBook.h"
#include "UI/SHoeMap.h"
#include "UI/HoeItemText.h"
#include "UI/SHoeOutfit.h"
#include "UI/SHoeHangar.h"
#include "UI/SHoeTalk.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Story/HoeStoryComponent.h"
#include "Story/HoeStoryPerson.h"
#include "UI/SHoeRental.h"
#include "UI/SHoeSurgery.h"
#include "UI/SHoeWorkshop.h"
#include "Interaction/HoeCraftingBench.h"
#include "Train/HoeInfirmaryTable.h"
#include "Train/HoeRailNetwork.h"
#include "Train/HoeTrainMap.h"
#include "Train/HoeTicketOffice.h"
#include "Train/HoeDriverSeat.h"
#include "HOERailVehiclePrototype.h"
#include "Interaction/HoeBench.h"
#include "Transport/HoeRentYard.h"
#include "World/HoeAirMast.h"
#include "World/HoeFerry.h"
#include "Train/HoeTrainSegment.h"
#include "World/HoeDistrictMap.h"
#include "World/HoeWorldClock.h"
#include "Visual/HoeLocalWeather.h"

#include "CanvasItem.h"
#include "Components/InputComponent.h"
#include "CanvasItem.h"
#include "Components/PrimitiveComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/Texture2D.h"
#include "Engine/GameViewportClient.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "TextureResource.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeDistrict, Log, All);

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

AHoeHUD::AHoeHUD()
{
	static ConstructorHelpers::FObjectFinder<UFont> Font(TEXT("/Engine/EngineFonts/Roboto.Roboto"));
	LabelFont = Font.Object;
}

void AHoeHUD::BeginPlay()
{
	Super::BeginPlay();

	// Сообщения движка на экране игроку не нужны, F2 их возвращает.
	GAreScreenMessagesEnabled = bDebugLines;
	if (PlayerOwner && PlayerOwner->IsLocalController())
	{
		EnableInput(PlayerOwner);
		if (InputComponent)
		{
			InputComponent->BindKey(EKeys::F1, IE_Pressed, this, &AHoeHUD::ToggleBook);
			InputComponent->BindKey(EKeys::I, IE_Pressed, this, &AHoeHUD::ToggleBag);
			InputComponent->BindKey(EKeys::M, IE_Pressed, this, &AHoeHUD::ToggleMap);
			InputComponent->BindKey(EKeys::F2, IE_Pressed, this, &AHoeHUD::ToggleDebugLines);
		}
	}
}

void AHoeHUD::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	CloseBook();
	CloseMap();
	CloseDesk();
	GAreScreenMessagesEnabled = true;
	Super::EndPlay(EndPlayReason);
}

AHoeCharacter* AHoeHUD::GetWindowOwner() const
{
	return PlayerOwner && GetWorld()->GetGameViewport() ? Cast<AHoeCharacter>(GetOwningPawn()) : nullptr;
}

void AHoeHUD::ToggleBag()
{
	AHoeCharacter* Character = GetWindowOwner();
	if (Desk.IsValid() || !Character || !Character->Health->IsAlive())
	{
		CloseDesk();
		return;
	}
	OpenDesk(SNew(SHoeOutfit, Character).OnClose(FSimpleDelegate::CreateUObject(this, &AHoeHUD::CloseDesk)));
}

void AHoeHUD::OpenDesk(const TSharedRef<SHoeDesk>& Window)
{
	CloseBook();
	CloseMap();
	CloseDesk();
	Desk = Window;
	ShowWindow(Window);
}

void AHoeHUD::CloseDesk()
{
	if (Desk.IsValid())
	{
		HideWindow(Desk.ToSharedRef());
		Desk.Reset();
	}
	StopTalkView();
}

void AHoeHUD::StartTalkView(const AHoeCharacter& Character, AActor& Person)
{
	const FVector Face = Person.GetActorLocation() + FVector(0.0, 0.0, 62.0);
	const FVector Side = (Character.GetActorLocation() - Person.GetActorLocation()).GetSafeNormal2D();
	// Лицо выше середины кадра: внизу лежит лист с ответами.
	const FVector Eye = Face + Side * 150.0 + FVector(0.0, 0.0, 6.0);
	FActorSpawnParameters Params;
	Params.ObjectFlags |= RF_Transient;
	TalkCamera = GetWorld()->SpawnActor<ACameraActor>(Eye, FRotator(-9.0, (-Side).Rotation().Yaw, 0.0), Params);
	if (TalkCamera)
	{
		TalkCamera->GetCameraComponent()->SetFieldOfView(62.0f);
		TalkCamera->GetCameraComponent()->SetConstraintAspectRatio(false);
		// Вагон едет, камера вместе с ним.
		TalkCamera->AttachToActor(&Person, FAttachmentTransformRules::KeepWorldTransform);
		PlayerOwner->HiddenActors.AddUnique(GetOwningPawn());
		PlayerOwner->SetViewTarget(TalkCamera);
	}
}

void AHoeHUD::StopTalkView()
{
	if (!TalkCamera)
	{
		return;
	}
	if (PlayerOwner)
	{
		PlayerOwner->HiddenActors.Remove(GetOwningPawn());
		if (PlayerOwner->GetViewTarget() == TalkCamera && GetOwningPawn())
		{
			PlayerOwner->SetViewTarget(GetOwningPawn());
		}
	}
	TalkCamera->Destroy();
	TalkCamera = nullptr;
}

bool AHoeHUD::OpenStand(AHoeInteractable& Stand)
{
	if (AHoeCharacter* Character = GetWindowOwner())
	{
		const FSimpleDelegate OnClose = FSimpleDelegate::CreateUObject(this, &AHoeHUD::CloseDesk);
		if (const AHoeTicketOffice* TicketOffice = Cast<AHoeTicketOffice>(&Stand))
		{
			OpenMap(nullptr, nullptr, TicketOffice);
			return true;
		}
		const AHoeCraftingBench* Bench = Cast<AHoeCraftingBench>(&Stand);
		if (Bench && !Bench->HasFixedRecipe())
		{
			OpenDesk(SNew(SHoeWorkshop, Character, &Stand)
				.OnClose(OnClose)
				.OnBag(FSimpleDelegate::CreateWeakLambda(this, [this]()
				{
					CloseDesk();
					ToggleBag();
				})));
			return true;
		}
		if (AHoeRentYard* Yard = Cast<AHoeRentYard>(&Stand))
		{
			OpenDesk(SNew(SHoeRental, Character, Yard).OnClose(OnClose));
			return true;
		}
		if (AHoeFlyerDesk* Keeper = Cast<AHoeFlyerDesk>(&Stand))
		{
			OpenDesk(SNew(SHoeHangar, Character, Keeper).OnClose(OnClose));
			return true;
		}
		if (AHoeStoryPerson* Person = Cast<AHoeStoryPerson>(&Stand))
		{
			// Собеседник должен быть в кадре.
			const FVector Way = Person->GetActorLocation() - Character->GetActorLocation();
			PlayerOwner->SetControlRotation(FRotator(-6.0, Way.Rotation().Yaw, 0.0));
			OpenDesk(SNew(SHoeTalk, Character, Person).OnClose(OnClose));
			StartTalkView(*Character, *Person);
			return true;
		}
		if (Stand.IsA<AHoeInfirmaryTable>())
		{
			OpenDesk(SNew(SHoeSurgery, Character, &Stand).OnClose(OnClose));
			return true;
		}
	}
	if (const AHoeTrainMap* WallMap = Cast<AHoeTrainMap>(&Stand))
	{
		OpenMap(WallMap);
		return true;
	}
	if (Stand.IsA<AHoeFerryMap>())
	{
		OpenMap(nullptr, AHoeDistrictMap::FindSea(GetWorld()));
		return true;
	}
	const EHoeBookPage Page = HoeBook::GetStandPage(Stand);
	if (Page == EHoeBookPage::Count)
	{
		return false;
	}
	OpenBook(Page);
	return true;
}

void AHoeHUD::OpenBook(EHoeBookPage Page)
{
	AHoeCharacter* Character = Cast<AHoeCharacter>(GetOwningPawn());
	UGameViewportClient* Viewport = GetWorld()->GetGameViewport();
	if (Book.IsValid())
	{
		Book->ShowPage(Page);
		return;
	}
	if (!Character || !Viewport || !PlayerOwner)
	{
		return;
	}

	CloseMap();
	CloseDesk();
	bBookHintDone = true;
	SAssignNew(Book, SHoeBook, Character, Page)
		.District_Lambda([this]()
		{
			const AHoeDistrictMap* Map = DistrictMap.Get();
			return Map && Map->Districts.IsValidIndex(CurrentDistrict) ? Map->Districts[CurrentDistrict].Title : FString();
		})
		.OnClose(FSimpleDelegate::CreateUObject(this, &AHoeHUD::CloseBook));
	ShowWindow(Book.ToSharedRef());
}

void AHoeHUD::ShowWindow(const TSharedRef<SWidget>& Window)
{
	GetWorld()->GetGameViewport()->AddViewportWidgetContent(Window, 10);

	// Зажатые клавиши отпускаем: иначе персонаж продолжил бы бежать или держать блок.
	PlayerOwner->FlushPressedKeys();
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Window);
	PlayerOwner->SetInputMode(Mode);
	PlayerOwner->SetShowMouseCursor(true);
}

void AHoeHUD::HideWindow(const TSharedRef<SWidget>& Window)
{
	if (UGameViewportClient* Viewport = GetWorld()->GetGameViewport())
	{
		Viewport->RemoveViewportWidgetContent(Window);
	}
	if (PlayerOwner)
	{
		PlayerOwner->SetShowMouseCursor(false);
		PlayerOwner->SetInputMode(FInputModeGameOnly());
	}
}

const AHoeDistrictMap* AHoeHUD::FindDistrictMap()
{
	const APawn* Pawn = GetOwningPawn();
	const AHoeDistrictMap* Known = DistrictMap.Get();
	const AHoeDistrictMap* Found = AHoeDistrictMap::Find(GetWorld(), Pawn ? Pawn->GetActorLocation() : FVector::ZeroVector, Known);
	if (Found != Known)
	{
		DistrictMap = Found;
		CurrentDistrict = INDEX_NONE;
	}
	return DistrictMap.Get();
}

void AHoeHUD::ToggleMap()
{
	if (MapWindow.IsValid())
	{
		CloseMap();
		return;
	}
	OpenMap();
}

void AHoeHUD::OpenMap(const AHoeTrainMap* WallMap, const AHoeDistrictMap* Sheet, const AHoeTicketOffice* TicketOffice)
{
	APawn* Pawn = GetOwningPawn();
	const AHoeDistrictMap* Map = Sheet ? Sheet : FindDistrictMap();
	if (!Pawn || !Map || !Map->HasMap() || !GetWorld()->GetGameViewport() || !PlayerOwner || Book.IsValid() || MapWindow.IsValid() || Desk.IsValid())
	{
		return;
	}
	SAssignNew(MapWindow, SHoeMap, Pawn, Map, MapGoal)
		.WallMap(WallMap)
		.TicketOffice(TicketOffice)
		.FixedSheet(Sheet != nullptr || TicketOffice != nullptr)
		.OnClose(FSimpleDelegate::CreateUObject(this, &AHoeHUD::CloseMap));
	ShowWindow(MapWindow.ToSharedRef());
	if (const AHoeCharacter* Character = Cast<AHoeCharacter>(Pawn))
	{
		Character->Story->NoteMapOpened();
	}
}

void AHoeHUD::CloseMap()
{
	if (MapWindow.IsValid())
	{
		HideWindow(MapWindow.ToSharedRef());
		MapWindow.Reset();
	}
}

void AHoeHUD::CloseBook()
{
	if (Book.IsValid())
	{
		HideWindow(Book.ToSharedRef());
		Book.Reset();
	}
}

void AHoeHUD::ToggleBook()
{
	if (Book.IsValid())
	{
		CloseBook();
	}
	else
	{
		OpenBook(EHoeBookPage::Character);
	}
}

void AHoeHUD::ToggleDebugLines()
{
	bDebugLines = !bDebugLines;
	GAreScreenMessagesEnabled = bDebugLines;
}

void AHoeHUD::DrawHUD()
{
	Super::DrawHUD();

	// NB: GetOwningPlayerPawn не существует — канонический путь у AHUD это GetOwningPawn() (docs UE 5.8 AHUD).
	APawn* Pawn = GetOwningPawn();
	if (!Pawn || !Canvas || Book.IsValid() || MapWindow.IsValid() || Desk.IsValid())
	{
		return;
	}

	if (bDebugLines)
	{
		DrawDebugLines(*Pawn);
	}
	else if (AHoeCharacter* Character = Cast<AHoeCharacter>(Pawn))
	{
		DrawMinimap(*Pawn);
		DrawPlayerHud(*Character);
	}
	DrawDistrictTitle(*Pawn);
	if(!AHOERailVehiclePrototype::FindDriverVehicle(Cast<ACharacter>(Pawn)))DrawCrosshair(*Pawn);

#if !UE_BUILD_SHIPPING && !UE_BUILD_TEST
	if (PlayerOwner && GetWorld()->GetMapName().EndsWith(TEXT("Province_West")))
	{
		AHoeWorldClock* Clock = AHoeWorldClock::Find(GetWorld());
		auto& Sky = HoeLocalWeather::Get(GetWorld());
		Sky.Input(PlayerOwner, Clock);
		const float Scale = GetUiScale();
		const FLinearColor Ink(.88f,.84f,.72f), Gold(1.f,.67f,.25f), Back(.013f,.02f,.026f,.96f);
		const float Left = 36.f * Scale;
		if (!Sky.bPanel)
		{
			if (GetWorld()->GetTimeSeconds() < 22.f)
			{
				DrawRect(Back, Left, 96*Scale, 234*Scale, 36*Scale);
				DrawLabel(TEXT("F7    Погода и время"), 17, 52, 103, Gold);
			}
		}
		else
		{
			DrawRect(Back, Left, 96*Scale, 394*Scale, 254*Scale);
			DrawRect(Gold, Left, 96*Scale, 3*Scale, 254*Scale);
			DrawLabel(TEXT("ПОГОДА И ВРЕМЯ"), 19, 56, 111, Gold);
			DrawLabel(TEXT("F7   Закрыть"), 15, 274, 114, Ink);
			DrawRect(Gold.CopyWithNewOpacity(.35f), Left + 20*Scale, 145*Scale, 354*Scale, Scale);
			DrawLabel(TEXT("F6"), 19, 56, 157, Gold);
			DrawLabel(Sky.Label(), 21, 205, 155, Ink);
			if (Clock && Clock->HasAuthority())
			{
				DrawLabel(TEXT("Shift / Ctrl + F6"), 17, 56, 193, Gold);
				DrawLabel(FString::Printf(TEXT("%s      ±2 ч"), *Clock->FormatTime()),18,205,192,Ink);
				DrawLabel(TEXT("Shift + F7"), 17, 56, 228, Gold);
				DrawLabel(FString::Printf(TEXT("Ход часов    ×%d"), Sky.Rates[Sky.SpeedIndex]),18,205,227,Ink);
			}
			else DrawLabel(TEXT("Часами управляет сервер"), 16,56,192,Ink);
			DrawRect(Gold.CopyWithNewOpacity(.35f), Left + 20*Scale, 264*Scale, 354*Scale, Scale);
			const float Visible = Sky.bRoof ? 0.f : Sky.Spore * (1.f - .7f * Sky.Rain);
			DrawLabel(FString::Printf(TEXT("Влажность  %.0f%%     Споры  %.0f%%"),100*Sky.Wet,100*Visible),17,56,276,Ink);
			DrawLabel(Sky.bRoof ? TEXT("Под укрытием") : TEXT("Под открытым небом"),15,56,309,Gold);
		}
	}
#endif
}

float AHoeHUD::GetUiScale() const
{
	return Canvas->SizeY / 1080.0f;
}

FSlateFontInfo AHoeHUD::GetLabelFont(int32 Size) const
{
	return HoeUiArt::GetFont(Size >= 16, FMath::Max(7, FMath::RoundToInt(Size * GetUiScale())));
}

float AHoeHUD::GetAnchoredX(float X, float Align) const
{
	// Ширина экрана бывает разной: X отсчитан от того края, к которому прижат рисунок.
	return Align * Canvas->SizeX + (X - Align * 1920.0f) * GetUiScale();
}

TArray<FString> AHoeHUD::WrapLabel(const FString& Text, int32 Size, float WrapWidth) const
{
	if (WrapWidth <= 0.0f)
	{
		return { Text };
	}
	const FSlateFontInfo Font = GetLabelFont(Size);
	const TSharedRef<FSlateFontMeasure> Measure = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
	TArray<FString> Words;
	TArray<FString> Lines;
	Text.ParseIntoArray(Words, TEXT(" "));
	for (const FString& Word : Words)
	{
		const FString Longer = Lines.Num() > 0 ? Lines.Last() + TEXT(" ") + Word : Word;
		if (Lines.Num() > 0 && Measure->Measure(Longer, Font).X <= WrapWidth * GetUiScale())
		{
			Lines.Last() = Longer;
		}
		else
		{
			Lines.Add(Word);
		}
	}
	return Lines;
}

FVector2D AHoeHUD::MeasureLabel(const FString& Text, int32 Size, float WrapWidth) const
{
	const FSlateFontInfo Font = GetLabelFont(Size);
	const TSharedRef<FSlateFontMeasure> Measure = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
	FVector2D Result = FVector2D::ZeroVector;
	for (const FString& Line : WrapLabel(Text, Size, WrapWidth))
	{
		Result.X = FMath::Max(Result.X, static_cast<double>(Measure->Measure(Line, Font).X));
		Result.Y += Measure->GetMaxCharacterHeight(Font);
	}
	return Result / GetUiScale();
}

float AHoeHUD::DrawLabel(const FString& Text, int32 Size, float X, float Y, const FLinearColor& Color, float Align, float WrapWidth)
{
	const float Scale = GetUiScale();
	const FSlateFontInfo Font = GetLabelFont(Size);
	const TSharedRef<FSlateFontMeasure> Measure = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
	const TArray<FString> Lines = WrapLabel(Text, Size, WrapWidth);
	const float AnchorX = GetAnchoredX(X, Align);
	const float LineHeight = Measure->GetMaxCharacterHeight(Font);
	for (int32 Index = 0; Index < Lines.Num(); ++Index)
	{
		const float Width = Measure->Measure(Lines[Index], Font).X;
		// Холст рисует текст, только если задан UFont; сам шрифт берётся из SlateFontInfo.
		FCanvasTextItem Item(FVector2D(AnchorX - Width * Align, Y * Scale + LineHeight * Index), FText::FromString(Lines[Index]), LabelFont, Color);
		Item.SlateFontInfo = Font;
		Item.BlendMode = SE_BLEND_Translucent;
		// Чернилам на бумаге тень не нужна.
		if (Color.GetLuminance() > 0.1f)
		{
			Item.EnableShadow(FLinearColor(0.0f, 0.0f, 0.0f, Color.A * 0.85f), FVector2D(1.5, 1.5));
		}
		Canvas->DrawItem(Item);
	}
	return LineHeight * Lines.Num() / Scale;
}

void AHoeHUD::DrawArt(const TCHAR* Name, float X, float Y, float Width, float Height, float Align, float Alpha, float Rotation, const FBox2D& Uv)
{
	if (UTexture2D* Texture = HoeUiArt::Get(Name))
	{
		const float Scale = GetUiScale();
		const FVector2D UvSize = Uv.GetSize();
		DrawTexture(Texture, GetAnchoredX(X, Align), Y * Scale, Width * Scale, Height * Scale, Uv.Min.X, Uv.Min.Y, UvSize.X, UvSize.Y,
			FLinearColor(1.0f, 1.0f, 1.0f, Alpha), BLEND_Translucent, 1.0f, false, Rotation, FVector2D(0.5, 0.5));
	}
}

void AHoeHUD::DrawPlate(const TCHAR* Name, float X, float Y, float Width, float Align)
{
	// Табличка 96 × 52: края по 24 не тянутся.
	constexpr float Height = 52.0f;
	constexpr float Edge = 24.0f;
	DrawArt(Name, X, Y, Edge, Height, Align, 1.0f, 0.0f, FBox2D(FVector2D(0.0, 0.0), FVector2D(0.25, 1.0)));
	DrawArt(Name, X + Edge, Y, Width - 2.0f * Edge, Height, Align, 1.0f, 0.0f, FBox2D(FVector2D(0.25, 0.0), FVector2D(0.75, 1.0)));
	DrawArt(Name, X + Width - Edge, Y, Edge, Height, Align, 1.0f, 0.0f, FBox2D(FVector2D(0.75, 0.0), FVector2D(1.0, 1.0)));
}

void AHoeHUD::DrawGauge(const TCHAR* Dial, float X, float Y, float Size, float Ratio, float Align)
{
	DrawArt(Dial, X, Y, Size, Size, Align);
	DrawArt(TEXT("Needle"), X, Y, Size, Size, Align, 1.0f, -135.0f + 270.0f * FMath::Clamp(Ratio, 0.0f, 1.0f));
}

void AHoeHUD::DrawPlayerHud(AHoeCharacter& Character)
{
    const auto* NarrowRail=AHOERailVehiclePrototype::FindDriverVehicle(&Character);
	const float Scale = GetUiScale();
	const FLinearColor Normal = HoeBook::GetToneColor(EHoeUiTone::Normal);
	const FLinearColor Brass = HoeBook::GetToneColor(EHoeUiTone::Good);
	const FLinearColor Vein = HoeBook::GetToneColor(EHoeUiTone::Vein);
	const FLinearColor Alarm = HoeBook::GetToneColor(EHoeUiTone::Alarm);

	// Слева внизу манометр здоровья, по центру силы. Числа есть в книге (docs/03 §9).
	const float HealthRatio = Character.Health->GetMax() > 0.0f ? Character.Health->GetCurrent() / Character.Health->GetMax() : 0.0f;
	const float StaminaRatio = Character.Stamina->GetMax() > 0.0f ? Character.Stamina->GetCurrent() / Character.Stamina->GetMax() : 0.0f;
    if(!NarrowRail)DrawGauge(TEXT("GaugeHealth"),36.0f,884.0f,160.0f,HealthRatio,0.0f);
    else DrawBar(GetAnchoredX(749.f,.5f),995.f*Scale,422.f*Scale,10.f*Scale,HealthRatio,FLinearColor(.8f,.28f,.22f),FLinearColor(0,0,0,.6f));
	DrawBar(GetAnchoredX(749.0f, 0.5f), 1021.0f * Scale, 422.0f * Scale, 14.0f * Scale, StaminaRatio, FLinearColor(0.80f, 0.60f, 0.28f), FLinearColor(0.0f, 0.0f, 0.0f, 0.6f));
	DrawArt(TEXT("Bar"), 730.0f, 1012.0f, 460.0f, 32.0f, 0.5f);
	const int32 TaintValue = Character.Taint->GetTaint();
	if (TaintValue > 0 && !NarrowRail)
	{
		DrawPlate(TEXT("Plate"), 204.0f, 984.0f, 140.0f, 0.0f);
		DrawLabel(FString::Printf(TEXT("Тлен %d"), TaintValue), 16, 228.0f, 997.0f, Vein);
	}
	if (!bBookHintDone && !NarrowRail)
	{
		DrawLabel(TEXT("F1: дорожная книга и все клавиши, I: сумка, M: карта"), 13, 40.0f, 852.0f, Normal);
	}

	// Справа внизу доска с оружием, инструментом и его нагревом.
    if(!NarrowRail)
    {
	const UHoeCombatComponent& Combat = *Character.Combat;
	const FString Weapon = HoeItemText::GetWeaponInHands(*Character.Inventory);
	FString Ammo;
	if (Combat.GetWeaponClass() == EHoeWeaponClass::SteamRifle)
	{
		Ammo = Combat.IsRifleReloading() ? FString(TEXT("перезарядка")) : FString::Printf(TEXT("патроны %d / %d"), Combat.GetRifleAmmo(), Combat.GetMaxRifleAmmo());
	}
	const UHoeResonanceToolComponent& Tools = *Character.ResonanceTools;
	FString Tool = UHoeResonanceToolComponent::GetToolDisplayName(Tools.GetActiveTool());
	if (Tools.IsOverheated())
	{
		Tool += TEXT("  перегрев");
	}
	DrawArt(TEXT("Panel"), 1484.0f, 914.0f, 400.0f, 132.0f, 1.0f);
	DrawGauge(TEXT("GaugeHeat"), 1766.0f, 928.0f, 104.0f, Tools.GetHeatPct() / 100.0f, 1.0f);
	// Имя может занять две строки, остальное встаёт под ним.
	const FLinearColor Plate(0.95f, 0.88f, 0.70f);
	float LineY = 930.0f;
	LineY += DrawLabel(Weapon, 16, 1750.0f, LineY, Plate, 1.0f, 236.0f) + 2.0f;
	if (!Ammo.IsEmpty())
	{
		LineY += DrawLabel(Ammo, 14, 1750.0f, LineY, Plate, 1.0f) + 2.0f;
	}
	DrawLabel(Tool, 15, 1750.0f, LineY, Tools.IsOverheated() ? Alarm : Vein, 1.0f);

    }
	// Машинист видит ход состава над полосой сил.
	const AHoeDriverSeat* Seat = AHoeDriverSeat::FindUnder(&Character);
	if (const AHoeTrainSegment* Train = Seat ? Seat->GetTrainSegment() : nullptr)
	{
		// По канону полный ход около 60 км/ч (docs/22), скорость на карте подогнана под её масштаб.
		constexpr float FullKmh = 60.0f;
		const float Share = Train->GetSpeedCm() / Train->GetCruiseSpeedCm();
		DrawArt(TEXT("Panel"), 690.0f, 858.0f, 540.0f, 132.0f, 0.5f);
		DrawGauge(TEXT("GaugeHeat"), 708.0f, 872.0f, 104.0f, Share, 0.5f);
		DrawLabel(FString::Printf(TEXT("%d км/ч   регулятор %d из %d"), FMath::RoundToInt32(Share * FullKmh), Train->GetRegulator(), AHoeTrainSegment::RegulatorNotches),
			18, 1020.0f, 878.0f, FLinearColor(0.95f, 0.88f, 0.70f), 0.5f);
		const FString Place = FString(AHoeTrainSegment::GetTrainStateName(Train->GetTrainState())) + TEXT(": ") + Train->GetStopTitle();
		DrawLabel(Place, 15, 1020.0f, 911.0f, Brass, 0.5f);
		DrawLabel(TEXT("W, S: ход   Пробел: свисток   V: вид   E: встать"), 12, 1020.0f, 944.0f, Normal, 0.5f);
	}

	// Седок видит ход, запас рывка и остаток проката.
	const AHoeMount* Mount = Character.GetMount();
	if (Mount && Mount->IsFlyer())
	{
		const FString Trouble = Mount->GetTroubleText();
		DrawArt(TEXT("Panel"), 690.0f, 858.0f, 540.0f, 132.0f, 0.5f);
		DrawGauge(TEXT("GaugeHeat"), 708.0f, 872.0f, 104.0f, Mount->GetFeed(), 0.5f);
		DrawLabel(FString::Printf(TEXT("%d км/ч   высота %d м   корм %d%%"), FMath::RoundToInt32(Mount->GetKmh()), FMath::RoundToInt32(Mount->GetHeightM()), FMath::RoundToInt32(Mount->GetFeed() * 100.0f)),
			18, 1020.0f, 878.0f, Mount->GetFeed() < 0.2f ? Alarm : FLinearColor(0.95f, 0.88f, 0.70f), 0.5f);
		DrawLabel(Trouble.IsEmpty() ? FString(Mount->GetSpec().Title) : Trouble, 15, 1020.0f, 911.0f, Trouble.IsEmpty() ? Brass : Alarm, 0.5f);
		DrawLabel(TEXT("W: тяга   S: тормоз   A, D: поворот"), 12, 1020.0f, 938.0f, Normal, 0.5f);
		DrawLabel(TEXT("Пробел: вверх   Ctrl: вниз   E: сойти на земле"), 12, 1020.0f, 957.0f, Normal, 0.5f);
	}
	else if (Mount)
	{
		const bool bMotor = Mount->GetKind() == EHoeMountKind::Motor;
		const FString Trouble = Mount->GetTroubleText();
		const int32 Left = FMath::CeilToInt(Mount->GetSecondsLeft());
		DrawArt(TEXT("Panel"), 690.0f, 858.0f, 540.0f, 132.0f, 0.5f);
		DrawGauge(TEXT("GaugeHeat"), 708.0f, 872.0f, 104.0f, Mount->GetWind(), 0.5f);
		DrawLabel(FString::Printf(TEXT("%d км/ч   прокат %d:%02d"), FMath::RoundToInt32(Mount->GetKmh()), Left / 60, Left % 60), 18, 1020.0f, 878.0f, Left < 300 ? Alarm : FLinearColor(0.95f, 0.88f, 0.70f), 0.5f);
		DrawLabel(Trouble.IsEmpty() ? FString(Mount->GetSpec().Title) : Trouble, 15, 1020.0f, 911.0f, Brass, 0.5f);
		DrawLabel(TEXT("W, S: ход   A, D: поворот   E: сойти"), 12, 1020.0f, 938.0f, Normal, 0.5f);
		DrawLabel(bMotor ? TEXT("Shift: дожим") : TEXT("Shift: галоп   Пробел: прыжок"), 12, 1020.0f, 957.0f, Normal, 0.5f);
	}

	// Справа вверху, под малой картой: взятое задание.
	const AHoeDistrictMap* Map = FindDistrictMap();
	float NoteTop = Map && Map->HasMap() ? 452.0f : 36.0f;
	const auto DrawNote = [this, Scale, &NoteTop](const FString& Title, const FString& Goal, const FString& Hint, bool bReady)
	{
		// Записка на обрывке бумаги.
		constexpr float NoteText = 340.0f;
		const float TitleHeight = MeasureLabel(Title, 18, NoteText).Y;
		const float GoalHeight = MeasureLabel(Goal, 13, NoteText).Y;
		const float NoteHeight = TitleHeight + GoalHeight + (Hint.IsEmpty() ? 0.0f : MeasureLabel(Hint, 13, NoteText).Y + 8.0f) + 34.0f;
		DrawRect(FLinearColor(0.0f, 0.0f, 0.0f, 0.5f), GetAnchoredX(1503.0f, 1.0f), (NoteTop + 3.0f) * Scale, 384.0f * Scale, (NoteHeight + 3.0f) * Scale);
		DrawArt(TEXT("Book"), 1500.0f, NoteTop, 384.0f, NoteHeight, 1.0f, 1.0f, 0.0f, FBox2D(FVector2D(0.60, 0.55), FVector2D(0.86, 0.55 + NoteHeight / 1250.0)));
		DrawLabel(Title, 18, 1862.0f, NoteTop + 12.0f, HoeUiArt::Ink, 1.0f, NoteText);
		DrawLabel(Goal, 13, 1862.0f, NoteTop + 18.0f + TitleHeight, bReady ? FLinearColor(0.24f, 0.065f, 0.008f) : HoeUiArt::Ink, 1.0f, NoteText);
		if (!Hint.IsEmpty())
		{
			DrawLabel(Hint, 13, 1862.0f, NoteTop + 26.0f + TitleHeight + GoalHeight, FLinearColor(0.24f, 0.065f, 0.008f), 1.0f, NoteText);
		}
		NoteTop += NoteHeight + 14.0f;
	};
	if (Character.Story->IsRunning())
	{
		const FHoeStoryStepInfo& Info = HoeStory::GetInfo(Character.Story->GetStep());
		DrawNote(Info.Quest, Info.Goal, Info.Hint, false);
	}
	const UHoeSocialEconomyComponent& Econ = *Character.Economy;
	if (!Econ.GetActiveContractId().IsEmpty())
	{
		FHoeContractDef Contract;
		const bool bKnown = FHoeContractLibrary::FindById(Econ.GetActiveContractId(), Contract);
		const bool bReady = Econ.IsActiveContractReady(Character.Inventory);
		const FString ContractTitle = bKnown ? Contract.Title.ToString() : FString(TEXT("Слух из таверны"));
		const FString Goal = bReady ? FString(TEXT("Готово, сдайте в кассу контрактов"))
			: bKnown ? FHoeContractLibrary::FormatRequirement(Contract, Econ.GetActiveContractProgress(), Character.Inventory)
			: FString::Printf(TEXT("Счёт: %d"), Econ.GetActiveContractProgress());
		DrawNote(ContractTitle, Goal, FString(), bReady);
	}

	// Слева вверху: только то, что требует внимания, под ним лента сообщений.
	// Тёмная подложка: светлый текст теряется на небе и окнах.
	const FLinearColor Backing(0.012f, 0.008f, 0.005f, 0.72f);
	float Y = 40.0f;
	const auto DrawAlert = [this, &Y, &Backing, Scale](const FString& Text, const FLinearColor& Color)
	{
		const FVector2D Size = MeasureLabel(Text, 15);
		DrawRect(Backing, 28.0f * Scale, (Y - 3.0f) * Scale, (Size.X + 24.0f) * Scale, (Size.Y + 6.0f) * Scale);
		Y += DrawLabel(Text, 15, 40.0f, Y, Color) + 9.0f;
	};
	if (const AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(UGameplayStatics::GetActorOfClass(GetWorld(), AHoeWeatherDirector::StaticClass())))
	{
		if (Weather->GetState() != EHoeResonanceState::Calm && Weather->GetStateAt(Character.GetActorLocation()) == EHoeResonanceState::Calm)
		{
			DrawAlert(FString::Printf(TEXT("%s вокруг, но огни держат Покой"), AHoeWeatherDirector::GetStateName(Weather->GetState())), FLinearColor(1.0f, 0.62f, 0.22f));
		}
		else if (Weather->GetState() != EHoeResonanceState::Calm)
		{
			const FString Site = Weather->GetActiveManifestation() != EHoeManifestationType::None
				? FString::Printf(TEXT(" · %s"), AHoeManifestationSite::GetTypeName(Weather->GetActiveManifestation())) : FString();
			DrawAlert(FString::Printf(TEXT("Резонанс: %s%s"), AHoeWeatherDirector::GetStateName(Weather->GetState()), *Site), Vein);
		}
	}
	const UHoePvpTerritoryComponent& Pvp = *Character.PvpTerritory;
	if (Pvp.IsInSeamFullLoot())
	{
		DrawAlert(TEXT("Шов: при гибели теряется вся сумка"), Alarm);
	}
	if (Pvp.IsPvpFlagged())
	{
		DrawAlert(TEXT("Флаг PvP поднят"), Alarm);
	}
	if (Pvp.GetBloodBountyWheels() > 0)
	{
		DrawAlert(FString::Printf(TEXT("Кровяные: %d колёс"), Pvp.GetBloodBountyWheels()), Alarm);
	}
	if (Econ.GetReadyMailCount() > 0)
	{
		DrawAlert(FString::Printf(TEXT("Почта: %d"), Econ.GetReadyMailCount()), Brass);
	}

	Y += 12.0f;
	TArray<FHoeHudToast> Toasts;
	Character.GatherActiveHudToasts(Toasts);
	const double RealNow = FPlatformTime::Seconds();
	for (const FHoeHudToast& Toast : Toasts)
	{
		const float Alpha = static_cast<float>(FMath::Clamp((Toast.ExpireRealTime - RealNow) / 0.6, 0.0, 1.0));
		const FVector2D Size = MeasureLabel(Toast.Text, 13, 560.0f);
		// Цвет игры приглушён к бумажному, чтобы лента не спорила с тревогой.
		const FLinearColor Color = FMath::Lerp(Normal, Toast.Color, 0.35f).CopyWithNewOpacity(Alpha);
		DrawRect(Backing.CopyWithNewOpacity(Backing.A * Alpha), 28.0f * Scale, (Y - 4.0f) * Scale, (Size.X + 24.0f) * Scale, (Size.Y + 8.0f) * Scale);
		Y += DrawLabel(Toast.Text, 13, 40.0f, Y, Color, 0.0f, 560.0f) + 12.0f;
	}

	// Пассажиру парома и лайнера: куда идёт судно и когда придёт.
	if (const AHoeVessel* Vessel = AHoeVessel::FindUnder(&Character))
	{
		const FString Text = Vessel->GetBoardText();
		const float Width = MeasureLabel(Text, 16).X + 60.0f;
		DrawPlate(TEXT("Plate"), 960.0f - Width * 0.5f, 786.0f, Width, 0.5f);
		DrawLabel(Text, 16, 960.0f, 800.0f, Brass, 0.5f);
	}

	// Внизу по центру: что сделает E.
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now >= NextTargetCheck)
	{
		NextTargetCheck = Now + 0.15;
		const UHoeInteractableRegistry* Registry = GetWorld()->GetSubsystem<UHoeInteractableRegistry>();
		AHoeInteractable* Target = AHoeBench::FindUnder(&Character);
		if (!Target)
		{
			Target = Character.Story->FindAwaited(300.0);
		}
		if (!Target && Registry)
		{
			Target = Registry->FindNearest(Character.GetActorLocation(), 300.0f);
		}
		// Машинисту и седоку подсказывает их панель.
		NearbyTarget = Target && !Seat && !Mount && !NarrowRail && Target->CanInteract(&Character) ? Target : nullptr;
	}
    if(NarrowRail){RailContextHint.Reset();DrawNarrowRailHud(Character,*NarrowRail);}
    else if(!Mount&&!Seat)DrawRailContext(Character);
    else RailContextHint.Reset();
	if (const AHoeInteractable* Target = Mount||NarrowRail||!RailContextHint.IsEmpty() ? nullptr : NearbyTarget.Get())
	{
		const FString Prompt = HoeBook::GetPrompt(*Target);
		const float PlateWidth = MeasureLabel(Prompt, 18).X + 60.0f;
		const float Left = 960.0f - (PlateWidth + 60.0f) * 0.5f;
		DrawPlate(TEXT("PlateLit"), Left, 846.0f, 56.0f, 0.5f);
		DrawLabel(TEXT("E"), 18, Left + 28.0f, 858.0f, HoeUiArt::Ink, 0.5f);
		DrawPlate(TEXT("Plate"), Left + 60.0f, 846.0f, PlateWidth, 0.5f);
		DrawLabel(Prompt, 18, Left + 60.0f + PlateWidth * 0.5f, 858.0f, Normal, 0.5f);
	}
}

void AHoeHUD::DrawDebugLines(APawn& Pawn)
{
	const UHoeHealthComponent* Health = Pawn.FindComponentByClass<UHoeHealthComponent>();
	const UHoeStaminaComponent* Stamina = Pawn.FindComponentByClass<UHoeStaminaComponent>();
	const UHoeCombatComponent* Combat = Pawn.FindComponentByClass<UHoeCombatComponent>();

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

	const UHoeResonanceToolComponent* ResTools = Pawn.FindComponentByClass<UHoeResonanceToolComponent>();
	if (Combat || ResTools)
	{
		const float HeatRatio = ResTools ? (ResTools->GetHeatPct() / 100.0f) : 0.0f;
		const bool bOver = ResTools && ResTools->IsOverheated();
		const FLinearColor HeatFill = bOver
			? FLinearColor(0.95f, 0.18f, 0.15f, 0.92f)
			: (HeatRatio > 0.65f ? FLinearColor(0.98f, 0.55f, 0.12f, 0.90f) : FLinearColor(0.16f, 0.78f, 0.92f, 0.88f));
		DrawBar(Margin, Y, BarWidth, BarHeight, HeatRatio, HeatFill, FLinearColor(0.0f, 0.0f, 0.0f, 0.55f));

		FString WeaponPart = TEXT("Оружие");
		if (Combat)
		{
			WeaponPart = UHoeCombatComponent::GetWeaponDisplayName(Combat->GetWeaponClass());
			if (Combat->GetWeaponClass() == EHoeWeaponClass::SteamRifle)
			{
				WeaponPart += Combat->IsRifleReloading()
					? TEXT(" [затвор...]")
					: FString::Printf(TEXT(" [%d/%d]"), Combat->GetRifleAmmo(), Combat->GetMaxRifleAmmo());
			}
		}

		FString ToolPart = TEXT("—");
		if (ResTools)
		{
			ToolPart = FString::Printf(
				TEXT("%s%s · %.0f%%%s"),
				UHoeResonanceToolComponent::GetToolDisplayName(ResTools->GetActiveTool()),
				ResTools->IsShieldMemoryArmed() ? TEXT(" [ВЗВ]") : TEXT(""),
				ResTools->GetHeatPct(),
				bOver ? TEXT(" ОТКАЗ!") : TEXT(""));
		}

		DrawText(
			FString::Printf(TEXT("[Tab] %s | [=] %s"), *WeaponPart, *ToolPart),
			bOver ? FLinearColor(1.0f, 0.45f, 0.45f) : FLinearColor::White,
			Margin + 8.0f,
			Y + 2.0f);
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

	// Провинция из 9 биомов релиза + Резонанс-погода и 6 публичных «Явлений» (спринты 6, 14, 22–23).
	{
		const UWorld* HudWorld = GetWorld();
		const EHoeBiomeId CurBiome = AHoeBiomeManager::FindActiveBiome(HudWorld);
		const FHoeBiomeProfile& BProf = FHoeBiomeLibrary::GetProfile(CurBiome);
		const FString BiomePrefix = FString::Printf(TEXT("[Ins] %d/9 %s (ст. «%s», %s)"),
			static_cast<int32>(CurBiome) + 1,
			*BProf.BiomeTitle.ToString(),
			*BProf.StationTitle.ToString(),
			*BProf.TierLabel);

		if (const AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(UGameplayStatics::GetActorOfClass(HudWorld, AHoeWeatherDirector::StaticClass())))
		{
			const EHoeResonanceState Resonance = Weather->GetState();
			const EHoeManifestationType Manif = Weather->GetActiveManifestation();
			FLinearColor WeatherColor = FLinearColor::White;
			if (Resonance == EHoeResonanceState::Alarm) { WeatherColor = FLinearColor(1.0f, 0.55f, 0.1f); }
			else if (Resonance == EHoeResonanceState::Manifest) { WeatherColor = FLinearColor(0.6f, 0.4f, 0.95f); }

			const FString ManifSuffix = (Manif != EHoeManifestationType::None)
				? FString::Printf(TEXT(" · Явление [O]: %s"), AHoeManifestationSite::GetTypeName(Manif))
				: TEXT(" · [0/O/Del — Босс IV]");
			DrawText(
				FString::Printf(TEXT("%s | Резонанс: %s%s"), *BiomePrefix, AHoeWeatherDirector::GetStateName(Resonance), *ManifSuffix),
				WeatherColor, Margin, Y + 26.0f);
		}
		else
		{
			DrawText(BiomePrefix, FLinearColor(0.85f, 0.92f, 0.98f), Margin, Y + 26.0f);
		}
	}

	// Крафт и контур имплантов (спринты 8, 12 — эпик E5): ресурсы, выбранный чертёж (Z/R), слоты тела и вес жилы.
	if (const UHoeInventoryComponent* Inventory = Pawn.FindComponentByClass<UHoeInventoryComponent>())
	{
		const FHoeItemDef* Selected = FHoeCraftLibrary::Find(Inventory->GetSelectedRecipeId());
		const FString RecipeStr = Selected
			? FString::Printf(TEXT("%s (%dл/%dж)"), *Selected->DisplayName, Selected->BrassCost, Selected->VeinCost)
			: TEXT("—");

		DrawText(
			FString::Printf(TEXT("Латунь %d · жила %d · предм. %d | Чертёж [Z/R]: %s"),
				Inventory->CountOf(FHoeCraftLibrary::BrassId()),
				Inventory->CountOf(FHoeCraftLibrary::VeinId()),
				Inventory->GetDistinctItemCount(),
				*RecipeStr),
			FLinearColor(0.85f, 0.75f, 0.45f), Margin, Y + 50.0f);

		const UHoeMasteryComponent* InvMastery = Pawn.FindComponentByClass<UHoeMasteryComponent>();
		const int32 EffMaxWeight = UHoeCombatSettings::Get().MaxVeinWeight
			+ ((InvMastery && InvMastery->HasActiveTechnique(EHoeMasteryTechnique::CarverPact)) ? 8 : 0);
		DrawText(
			FString::Printf(TEXT("Импланты %d/%d · вес жилы %d/%d · билд: урон %+.0f%%, реген %+.0f%%"),
				Inventory->GetEquippedImplantCount(),
				FHoeCraftLibrary::TotalBodySlots,
				Inventory->GetTotalVeinWeight(),
				EffMaxWeight,
				Inventory->GetTotalDamageBonusPct(),
				Inventory->GetTotalRegenBonusPct()),
			FLinearColor(0.45f, 0.88f, 0.90f), Margin, Y + 72.0f);
	}

	// Тлен-шкала 0..100 и Путь Эхо (спринты 8, 12, 20: молельня Синода [E] / обряд [↓] при >=100).
	if (const UHoeTaintComponent* Taint = Pawn.FindComponentByClass<UHoeTaintComponent>())
	{
		const int32 Value = Taint->GetTaint();
		const int32 MaxVal = Taint->GetMaxTaint();
		FLinearColor TaintColor = FLinearColor::White;
		if (Taint->IsEchoPathActive()) { TaintColor = FLinearColor(0.25f, 0.98f, 0.92f); }
		else if (Value >= 75) { TaintColor = FLinearColor(0.95f, 0.25f, 0.30f); }
		else if (Value >= 50) { TaintColor = FLinearColor(0.75f, 0.35f, 0.88f); }
		else if (Value >= 25) { TaintColor = FLinearColor(0.92f, 0.62f, 0.22f); }

		const FString EchoHint = (Value >= MaxVal || Taint->IsEchoPathActive()) ? TEXT(" · [↓] Путь Эхо") : TEXT("");
		DrawText(
			FString::Printf(TEXT("Тлен: %d/%d (%s)%s"), Value, MaxVal, Taint->GetThresholdLabel(), *EchoHint),
			TaintColor, Margin, Y + 94.0f);
	}

	// MMO-экономика слайса (спринт 13, эпик E7): колёсы, цех, почта-телеграф и режим стоек [H].
	if (const UHoeSocialEconomyComponent* Econ = Pawn.FindComponentByClass<UHoeSocialEconomyComponent>())
	{
		const FString GuildStr = Econ->GetGuildId() > 0 ? Econ->GetGuildName() : TEXT("нет");
		const int32 ReadyMail = Econ->GetReadyMailCount();
		const int32 TransitMail = Econ->GetInTransitMailCount();
		const FString TransitStr = TransitMail > 0
			? FString::Printf(TEXT(" (+%d в пути, ~%.0fс)"), TransitMail, Econ->GetMinRemainingTransitSeconds())
			: TEXT("");

		DrawText(
			FString::Printf(TEXT("Колёсы: %d · Цех: %s · Почта: %d гот.%s | [H] %s"),
				Econ->GetWheels(),
				*GuildStr,
				ReadyMail,
				*TransitStr,
				UHoeSocialEconomyComponent::GetOpModeLabel(Econ->GetOpMode())),
			ReadyMail > 0 ? FLinearColor(0.35f, 1.0f, 0.55f) : FLinearColor(0.95f, 0.82f, 0.40f),
			Margin, Y + 116.0f);
	}

	// Репутация фракций (спринт 10, 14: 25 ступеней): рисуется строго на Canvas локального игрока.
	if (const UHoeFactionComponent* Factions = Pawn.FindComponentByClass<UHoeFactionComponent>())
	{
		DrawText(Factions->BuildHudSummaryLine(), FLinearColor(0.78f, 0.82f, 0.90f), Margin, Y + 138.0f);
	}

	// Контракты «Пепельного бора» (спринт 14, эпик E3: 30 контрактов Collect / Kill / Explore + слухи таверны).
	if (const UHoeSocialEconomyComponent* Econ = Pawn.FindComponentByClass<UHoeSocialEconomyComponent>())
	{
		const UHoeInventoryComponent* InvForContract = Pawn.FindComponentByClass<UHoeInventoryComponent>();
		const bool bReady = Econ->IsActiveContractReady(InvForContract);
		DrawText(
			Econ->BuildContractHudLine(InvForContract),
			bReady ? FLinearColor(0.35f, 1.0f, 0.50f) : FLinearColor(0.92f, 0.88f, 0.65f),
			Margin,
			Y + 160.0f);
	}

	// Телеметрия закрытого теста и гейта G2 (спринт 15, эпик E8): KPI слайса и быстрые клавиши [,] [.] [/].
	if (const UHoeMetricsLogger* Metrics = Pawn.FindComponentByClass<UHoeMetricsLogger>())
	{
		const FLinearColor KpiColor = Metrics->IsSliceImplantKpiReached()
			? FLinearColor(0.45f, 0.98f, 0.65f)
			: FLinearColor(0.68f, 0.74f, 0.80f);
		DrawText(Metrics->BuildG2HudLine(), KpiColor, Margin, Y + 182.0f);
	}

	// Горизонтальное Мастерство 12 промыслов × 100 тиров и 3 слота техник (спринт 20, F3.2).
	if (const UHoeMasteryComponent* Mastery = Pawn.FindComponentByClass<UHoeMasteryComponent>())
	{
		DrawText(Mastery->BuildHudSummaryLine(), FLinearColor(0.88f, 0.82f, 0.56f), Margin, Y + 204.0f);
	}

	// Территориальное PvP, Риск-зона «Шов» и Страхование экспедиций (спринт 21, F3.3).
	if (const UHoePvpTerritoryComponent* Pvp = Pawn.FindComponentByClass<UHoePvpTerritoryComponent>())
	{
		FLinearColor PvpColor(0.62f, 0.86f, 0.96f);
		if (Pvp->IsInSeamFullLoot())
		{
			PvpColor = FLinearColor(1.0f, 0.32f, 0.36f);
		}
		else if (Pvp->IsPvpFlagged() || Pvp->GetBloodBountyWheels() > 0)
		{
			PvpColor = FLinearColor(1.0f, 0.68f, 0.25f);
		}
		DrawText(Pvp->BuildHudSummaryLine(), PvpColor, Margin, Y + 226.0f);
	}

	// Личное купе VWS «Вечного Состава» + Провинциальная кампания S1 «Пепел» (спринт 24, F3.6).
	{
		const UHoeVwsCompartmentComponent* VwsHud = Pawn.FindComponentByClass<UHoeVwsCompartmentComponent>();
		const FString VwsPart = VwsHud ? VwsHud->BuildHudSnippet() : TEXT("Купе VWS [Bksp]");
		// Спринт 28 / F4.3: строку сезона даёт активный Game Feature-плагин; вне волны — «межсезонье».
		bool bS1Done = false;
		const FString CampPart = UHoeSeasonSubsystem::BuildHudSnippet(GetWorld(), bS1Done);
		DrawText(
			FString::Printf(TEXT("%s | %s"), *VwsPart, *CampPart),
			bS1Done ? FLinearColor(1.0f, 0.88f, 0.32f) : FLinearColor(0.86f, 0.78f, 0.96f),
			Margin,
			Y + 248.0f);
	}
}

void AHoeHUD::DrawCrosshair(const APawn& Pawn)
{
	// Прицел в центре экрана (в овер-плечо зуме штуцера — латунное перекрестие Синода).
	const float CenterX = Canvas->SizeX * 0.5f;
	const float CenterY = Canvas->SizeY * 0.5f;
	const AHoeCharacter* AimChar = Cast<AHoeCharacter>(&Pawn);
	if (AimChar && AimChar->IsRifleAiming())
	{
		const FLinearColor BrassSight(0.98f, 0.78f, 0.28f, 0.92f);
		DrawRect(BrassSight, CenterX - 18.0f, CenterY - 1.0f, 11.0f, 2.0f);
		DrawRect(BrassSight, CenterX + 7.0f,  CenterY - 1.0f, 11.0f, 2.0f);
		DrawRect(BrassSight, CenterX - 1.0f,  CenterY - 18.0f, 2.0f, 11.0f);
		DrawRect(BrassSight, CenterX - 1.0f,  CenterY + 7.0f,  2.0f, 11.0f);
		DrawRect(FLinearColor(1.0f, 0.95f, 0.65f, 0.95f), CenterX - 1.5f, CenterY - 1.5f, 3.0f, 3.0f);
	}
	else
	{
		DrawRect(FLinearColor(1.0f, 1.0f, 1.0f, 0.8f), CenterX - 2.0f, CenterY - 2.0f, 4.0f, 4.0f);
	}
	if (AimChar && !AimChar->GetMount() && AimChar->ResonanceTools->GetActiveTool() == EHoeResonanceToolType::PullHook && !AimChar->ResonanceTools->IsOverheated())
	{
		DrawHookMark(*AimChar, CenterX, CenterY);
	}
}

void AHoeHUD::DrawHookMark(const AHoeCharacter& Character, float X, float Y)
{
	// Скобы вокруг прицела: крюк достаёт. Под ними, чем кончится рывок.
	FVector Origin;
	FRotator View;
	Character.GetActorEyesViewPoint(Origin, View);
	if (const APlayerCameraManager* Camera = PlayerOwner ? PlayerOwner->PlayerCameraManager : nullptr)
	{
		Origin = Camera->GetCameraLocation();
		View = Camera->GetCameraRotation();
	}
	const FHoeHookAim Aim = Character.Hook->FindHold(Origin, View.Vector());
	const TCHAR* Word = nullptr;
	switch (Aim.Hold)
	{
		case EHoeHookHold::Floor: Word = TEXT("встать"); break;
		case EHoeHookHold::Ledge: Word = TEXT("залезть"); break;
		case EHoeHookHold::Wall:  Word = TEXT("повиснуть"); break;
		case EHoeHookHold::Body:  Word = TEXT("рывок"); break;
		default: return;
	}
	const double Distance = FVector::Dist(Aim.Point, Character.GetActorLocation());
	// Под ногами подсказка только мешает.
	if (Distance < 350.0)
	{
		return;
	}
	const float Scale = GetUiScale();
	const FLinearColor Color = Aim.Hold == EHoeHookHold::Body ? FLinearColor(0.95f, 0.35f, 0.20f, 0.9f) : FLinearColor(0.30f, 0.92f, 0.88f, 0.9f);
	const float Gap = 15.0f * Scale;
	const float Arm = 7.0f * Scale;
	const float Thick = FMath::Max(1.0f, 2.0f * Scale);
	for (const float Side : { -1.0f, 1.0f })
	{
		DrawRect(Color, X + Side * Gap - Thick * 0.5f, Y - Arm, Thick, Arm * 2.0f);
		DrawRect(Color, Side < 0.0f ? X - Gap : X + Gap - Arm, Y - Arm, Arm, Thick);
		DrawRect(Color, Side < 0.0f ? X - Gap : X + Gap - Arm, Y + Arm - Thick, Arm, Thick);
	}
	DrawLabel(FString::Printf(TEXT("%s, %.0f м"), Word, Distance / 100.0), 13, 960.0f, 562.0f, Color, 0.5f);
}

void AHoeHUD::DrawMinimap(const APawn& Pawn)
{
	const AHoeDistrictMap* Map = FindDistrictMap();
	UTexture2D* Sheet = Map && Map->HasMap() ? HoeUiArt::Get(*Map->MapArt) : nullptr;
	if (!Sheet || !Sheet->GetResource())
	{
		return;
	}
	constexpr float Radius = 112.0f;
	constexpr float Rim = 14.0f;
	constexpr float MiddleX = 1920.0f - 36.0f - Radius - Rim;
	constexpr float MiddleY = 36.0f + Radius + Rim;
	constexpr int32 Sides = 48;

	// В поезде видно дальше: на ходу 600 м мелькнули бы за полминуты.
	const AActor* Floor = APawn::GetMovementBaseActor(&Pawn);
	const double Speed = FMath::Max(Pawn.GetVelocity().Size2D(), Floor ? Floor->GetVelocity().Size2D() : 0.0);
	// В море на малой карте должен быть виден хотя бы один берег.
	MinimapReachCm = FMath::FInterpTo(MinimapReachCm, Map->IsSeaSheet() ? 1200000.0 : Speed > 1200.0 ? 280000.0 : 120000.0, static_cast<double>(GetWorld()->GetDeltaSeconds()), 1.5);

	const float Scale = GetUiScale();
	const FVector2D Middle(GetAnchoredX(MiddleX, 1.0f), MiddleY * Scale);
	const FVector2D Here(Pawn.GetActorLocation());
	const double PixelsPerCm = Radius * Scale / MinimapReachCm;
	const auto ToUv = [Map](const FVector2D& World) { return (World - Map->MapOrigin) / Map->MapSize; };
	const auto Edge = [](int32 Corner)
	{
		const double Angle = UE_DOUBLE_TWO_PI * Corner / Sides;
		return FVector2D(FMath::Cos(Angle), FMath::Sin(Angle));
	};

	// Круг из треугольников: холст не умеет обрезать картинку по кругу.
	TArray<FCanvasUVTri> Fan;
	for (int32 Index = 0; Index < Sides; ++Index)
	{
		FCanvasUVTri& Tri = Fan.AddDefaulted_GetRef();
		Tri.V0_Pos = Middle;
		Tri.V1_Pos = Middle + Edge(Index) * Radius * Scale;
		Tri.V2_Pos = Middle + Edge(Index + 1) * Radius * Scale;
		Tri.V0_UV = ToUv(Here);
		Tri.V1_UV = ToUv(Here + Edge(Index) * MinimapReachCm);
		Tri.V2_UV = ToUv(Here + Edge(Index + 1) * MinimapReachCm);
		Tri.V0_Color = Tri.V1_Color = Tri.V2_Color = FLinearColor::White;
	}
	FCanvasTriangleItem Disc(Fan, Sheet->GetResource());
	Disc.BlendMode = SE_BLEND_Opaque;
	Canvas->DrawItem(Disc);

	if (const AHoeRailNetwork* Network = Map->IsSeaSheet() ? nullptr : AHoeRailNetwork::Find(GetWorld()))
	{
		const FVector2D Shift = FVector2D(Network->GetActorLocation()) - Here;
		const double ReachSq = FMath::Square(MinimapReachCm * 0.98);
		for (const FHoeRailLine& Line : Network->Lines)
		{
			for (int32 Index = 1; Index < Line.Points.Num(); ++Index)
			{
				const FVector2D A = FVector2D(Line.Points[Index - 1]) + Shift;
				const FVector2D B = FVector2D(Line.Points[Index]) + Shift;
				if (A.SizeSquared() < ReachSq && B.SizeSquared() < ReachSq)
				{
					const FVector2D From = Middle + A * PixelsPerCm;
					const FVector2D To = Middle + B * PixelsPerCm;
					DrawLine(From.X, From.Y, To.X, To.Y, FLinearColor(0.16f, 0.02f, 0.012f), 2.2f * Scale);
				}
			}
		}
	}

	const auto DrawIcon = [this, Scale](const TCHAR* Art, const FVector2D& At, float Size, float Rotation)
	{
		if (UTexture2D* Texture = HoeUiArt::Get(Art))
		{
			DrawTexture(Texture, At.X - Size * Scale * 0.5, At.Y - Size * Scale * 0.5, Size * Scale, Size * Scale, 0.0f, 0.0f, 1.0f, 1.0f,
				FLinearColor::White, BLEND_Translucent, 1.0f, false, Rotation, FVector2D(0.5, 0.5));
		}
	};
	DrawIcon(TEXT("MapRing"), Middle, (Radius + Rim) * 2.0f, 0.0f);

	TArray<FHoeMapItem> Items = HoeMap::Gather(*GetWorld(), *Map);
	if (MapGoal->IsSet())
	{
		Items.Add({ FString(), EHoeMapMarkKind::Goal, MapGoal->GetValue() });
	}
	const FHoeMapItem* NearStation = nullptr;
	for (const FHoeMapItem& Item : Items)
	{
		if (Item.Kind == EHoeMapMarkKind::Station
			&& (!NearStation || FVector2D::DistSquared(Item.Location, Here) < FVector2D::DistSquared(NearStation->Location, Here)))
		{
			NearStation = &Item;
		}
	}
	for (const FHoeMapItem& Item : Items)
	{
		const FVector2D Offset = Item.Location - Here;
		const double Distance = Offset.Size();
		const bool bPinned = &Item == NearStation || Item.Kind == EHoeMapMarkKind::Train || Item.Kind == EHoeMapMarkKind::Mount || Item.Kind == EHoeMapMarkKind::Goal;
		if (Distance > MinimapReachCm * 0.94 && !bPinned)
		{
			continue;
		}
		const double Along = FMath::Min(Distance, MinimapReachCm * 0.97);
		DrawIcon(HoeMap::GetArt(Item.Kind), Middle + Offset.GetSafeNormal() * Along * PixelsPerCm, Distance > Along ? 20.0f : 26.0f, 0.0f);
	}
	const AHoeCharacter* Seeker = Cast<AHoeCharacter>(&Pawn);
	FVector2D Area;
	double AreaRadius = 0.0;
	if (Seeker && Seeker->Story->GetSearchArea(Area, AreaRadius) && !Map->IsSeaSheet())
	{
		const FVector2D Offset = Area - Here;
		const double ReachSq = FMath::Square(MinimapReachCm * 0.98);
		for (int32 Index = 0; Index < Sides; ++Index)
		{
			const FVector2D A = Offset + Edge(Index) * AreaRadius;
			const FVector2D B = Offset + Edge(Index + 1) * AreaRadius;
			if (A.SizeSquared() < ReachSq && B.SizeSquared() < ReachSq)
			{
				const FVector2D From = Middle + A * PixelsPerCm;
				const FVector2D To = Middle + B * PixelsPerCm;
				DrawLine(From.X, From.Y, To.X, To.Y, FLinearColor(0.75f, 0.03f, 0.02f), 3.0f * Scale);
			}
		}
	}
	DrawIcon(TEXT("MapPlayer"), Middle, 30.0f, Pawn.GetViewRotation().Yaw + 90.0f);

	// Подписи прижаты к правому краю экрана вместе с картой, поэтому середину считаем сами.
	float Y = MiddleY + Radius + Rim + 2.0f;
	const AHoeWorldClock* Clock = AHoeWorldClock::Find(GetWorld());
	if (Clock)
	{
		// В окошке часов крутится диск: днём видно солнце, ночью Мельницу с Венцом.
		constexpr float Dial = 78.0f;
		const FVector2D DialAt = Middle + FVector2D(-46.0, Y + Dial * 0.5f - MiddleY) * Scale;
		DrawIcon(TEXT("DayDisc"), DialAt, Dial * 0.84f, static_cast<float>(Clock->GetSunAngle() - 90.0));
		DrawIcon(TEXT("DayRim"), DialAt, Dial, 0.0f);
		const FString Time = Clock->FormatTime();
		const TCHAR* Part = AHoeWorldClock::GetDayPartName(Clock->GetDayPart());
		constexpr float TextX = MiddleX + 42.0f;
		DrawLabel(Time, 24, TextX + MeasureLabel(Time, 24).X * 0.5f, Y + 10.0f, HoeBook::GetToneColor(EHoeUiTone::Normal), 1.0f);
		DrawLabel(Part, 14, TextX + MeasureLabel(Part, 14).X * 0.5f, Y + 45.0f, HoeBook::GetToneColor(EHoeUiTone::Good), 1.0f);
		Y += Dial + 2.0f;
	}
	const auto DrawCaption = [this, &Y](const FString& Text, int32 Size, EHoeUiTone Tone)
	{
		Y += DrawLabel(Text, Size, MiddleX + MeasureLabel(Text, Size).X * 0.5f, Y, HoeBook::GetToneColor(Tone), 1.0f);
	};
	if (Clock)
	{
		DrawCaption(Clock->FormatDate(), 13, EHoeUiTone::Normal);
	}
	if (Map->Districts.IsValidIndex(CurrentDistrict))
	{
		DrawCaption(Map->Districts[CurrentDistrict].Title, 16, EHoeUiTone::Normal);
	}
	if (MapGoal->IsSet())
	{
		DrawCaption(TEXT("До метки ") + HoeMap::FormatDistance(FVector2D::Distance(Here, MapGoal->GetValue())), 13, EHoeUiTone::Good);
	}
}

void AHoeHUD::DrawDistrictTitle(const APawn& Pawn)
{
	constexpr double CheckPeriod = 0.5;
	constexpr double FadeIn = 0.6;
	constexpr double Hold = 4.0;
	constexpr double FadeOut = 1.2;

	const double Now = GetWorld()->GetTimeSeconds();
	if (Now >= NextDistrictCheck)
	{
		NextDistrictCheck = Now + CheckPeriod;
		if (const AHoeDistrictMap* Map = FindDistrictMap())
		{
			const int32 District = Map->FindDistrict(Pawn.GetActorLocation(), CurrentDistrict);
			if (District != CurrentDistrict)
			{
				CurrentDistrict = District;
				DistrictShownAt = Now;
				UE_LOG(LogHoeDistrict, Log, TEXT("Вход в район: %s"), Map->Districts.IsValidIndex(District) ? *Map->Districts[District].Title : TEXT("нет"));
			}
		}
	}

	const AHoeDistrictMap* Map = DistrictMap.Get();
	const double Age = Now - DistrictShownAt;
	if (!Map || !Map->Districts.IsValidIndex(CurrentDistrict) || Age > FadeIn + Hold + FadeOut)
	{
		return;
	}

	const float Alpha = static_cast<float>(FMath::Clamp(FMath::Min(Age / FadeIn, (FadeIn + Hold + FadeOut - Age) / FadeOut), 0.0, 1.0));
	const FHoeDistrict& District = Map->Districts[CurrentDistrict];

	// Табличка входа в зону для запада, docs/assets/ui/labels.
	DrawArt(TEXT("BannerWest"), 500.0f, 90.0f, 920.0f, 225.0f, 0.5f, Alpha);
	DrawLabel(District.Title, 38, 960.0f, 158.0f, HoeUiArt::Ink.CopyWithNewOpacity(Alpha), 0.5f);
	const FString& Province = District.Province.IsEmpty() ? Map->ProvinceTitle : District.Province;
	DrawLabel(District.Subtitle.IsEmpty() ? Province : FString::Printf(TEXT("%s · %s"), *Province, *District.Subtitle),
		17, 960.0f, 230.0f, HoeUiArt::Ink.CopyWithNewOpacity(Alpha), 0.5f);
}

void AHoeHUD::DrawBar(float X, float Y, float Width, float Height, float Ratio, const FLinearColor& Fill, const FLinearColor& Background)
{
	DrawRect(Background, X, Y, Width, Height);
	DrawRect(Fill, X, Y, Width * FMath::Clamp(Ratio, 0.0f, 1.0f), Height);
}
