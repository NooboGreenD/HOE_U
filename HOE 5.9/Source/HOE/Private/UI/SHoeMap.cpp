#include "UI/SHoeMap.h"
#include "UI/HoeUiArt.h"
#include "Story/HoeStoryComponent.h"

#include "Character/HoeCharacter.h"
#include "Components/HoeHealthComponent.h"
#include "Economy/HoeEconomyTypes.h"
#include "Train/HoeRailNetwork.h"
#include "Train/HoeStationHub.h"
#include "Train/HoeTrainCar.h"
#include "Train/HoeTicketOffice.h"
#include "Train/HoeContinentalDispatcher.h"
#include "Train/HoeTrainMap.h"
#include "Train/HoeTrainSegment.h"
#include "World/HoeDistrictMap.h"
#include "Transport/HoeMount.h"
#include "World/HoeAirMast.h"
#include "World/HoeAirship.h"
#include "World/HoeFerry.h"

#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Pawn.h"
#include "Rendering/DrawElements.h"

namespace
{
	constexpr double MaxMapZoom = 24.0;
	constexpr double MapBorder = 14.0;
	/** На листе нужна одна точка пути из десяти: они стоят через 20 м. */
	constexpr int32 RailStep = 10;
	/** Отошёл от стены дальше: окно закрывается. */
	constexpr double WallMapReachCm = 450.0;
	const FLinearColor MapBrass(0.42f, 0.27f, 0.10f);
	const FLinearColor MapPaper(0.80f, 0.70f, 0.50f);

	constexpr EHoeMapMarkKind Legend[] = { EHoeMapMarkKind::Train, EHoeMapMarkKind::Station, EHoeMapMarkKind::Town, EHoeMapMarkKind::Village, EHoeMapMarkKind::Shard,
		EHoeMapMarkKind::Craft, EHoeMapMarkKind::Landmark, EHoeMapMarkKind::Ferry, EHoeMapMarkKind::AirMast, EHoeMapMarkKind::Airship,
		EHoeMapMarkKind::Mount, EHoeMapMarkKind::Goal };

	TSharedPtr<FSlateImageBrush> MakeBrush(const TCHAR* Name, const FVector2D& Size)
	{
		UTexture2D* Texture = HoeUiArt::Get(Name);
		return Texture ? MakeShared<FSlateImageBrush>(Texture, Size) : TSharedPtr<FSlateImageBrush>();
	}

	bool IsMainMark(EHoeMapMarkKind Kind)
	{
		return Kind == EHoeMapMarkKind::Station || Kind == EHoeMapMarkKind::Train || Kind == EHoeMapMarkKind::Ferry || Kind == EHoeMapMarkKind::Airship || Kind == EHoeMapMarkKind::Goal;
	}

	/** Издали такие метки слились бы в пятно. */
	bool IsSmallMark(EHoeMapMarkKind Kind)
	{
		return Kind == EHoeMapMarkKind::Village || Kind == EHoeMapMarkKind::Craft;
	}

	double GetIconSize(EHoeMapMarkKind Kind)
	{
		return IsMainMark(Kind) ? 34.0 : IsSmallMark(Kind) ? 22.0 : 28.0;
	}
}

TArray<FHoeMapItem> HoeMap::Gather(const UWorld& World, const AHoeDistrictMap& Map)
{
	TArray<FHoeMapItem> Out;
	for (const FHoeMapMark& Mark : Map.Marks)
	{
		Out.Add({ Mark.Title, Mark.Kind, Mark.Location });
	}
	for (TActorIterator<AHoeFerry> It(&World); It; ++It)
	{
		const FVector2D Place(It->GetActorLocation());
		if (Map.HasMap() && Map.GetDistanceTo(Place) <= 0.0)
		{
			Out.Add({ It->GetBoardText(), EHoeMapMarkKind::Ferry, Place });
		}
	}
	for (TActorIterator<AHoeAirMast> It(&World); It; ++It)
	{
		const FVector2D Place(It->GetActorLocation());
		if (Map.HasMap() && Map.GetDistanceTo(Place) <= 0.0)
		{
			Out.Add({ TEXT("Мачта: ") + It->Title, EHoeMapMarkKind::AirMast, Place });
		}
	}
	for (TActorIterator<AHoeAirship> It(&World); It; ++It)
	{
		const FVector2D Place(It->GetActorLocation());
		if (Map.HasMap() && Map.GetDistanceTo(Place) <= 0.0)
		{
			Out.Add({ It->GetBoardText(), EHoeMapMarkKind::Airship, Place });
		}
	}
	if (Map.IsSeaSheet())
	{
		return Out;
	}
	for (TActorIterator<AHoeStationHub> It(&World); It; ++It)
	{
		const FVector2D Place(It->GetActorLocation());
		// Два перрона одного пункта на карте одна станция.
		const bool bKnown = Out.ContainsByPredicate([&](const FHoeMapItem& Item)
		{
			return Item.Kind == EHoeMapMarkKind::Station && Item.Title == It->StationTitle && FVector2D::Distance(Item.Location, Place) < 100000.0;
		});
		// Станции другого материка стоят на своём листе.
		if (!bKnown && (!Map.HasMap() || Map.GetDistanceTo(Place) <= 0.0))
		{
			Out.Add({ It->StationTitle, EHoeMapMarkKind::Station, Place });
		}
	}
	// Сам AHoeTrainSegment стоит на месте, по рельсам едут вагоны: метка идёт за паровозом.
	for (TActorIterator<AHoeTrainCar> It(&World); It; ++It)
	{
		if (It->GetCarRoleIndex() == AHoeTrainCar::LocomotiveRole)
		{
			FString Title = TEXT("Вечный Состав");
			for (const FName& Tag : It->Tags)
			{
				const FString Id = Tag.ToString();
				if (Id.StartsWith(TEXT("P_")) || Id.StartsWith(TEXT("F_"))) { Title = Id; break; }
			}
			Out.Add({ Title, EHoeMapMarkKind::Train, FVector2D(It->GetActorLocation()) });
		}
	}
	// Только свой и только когда с него сошли.
	const APlayerController* Player = World.GetFirstPlayerController();
	const AHoeCharacter* Owner = Player ? Cast<AHoeCharacter>(Player->GetPawn()) : nullptr;
	for (const AHoeMount* Mount : { AHoeMount::FindRented(Owner), AHoeMount::FindFlyer(Owner) })
	{
		if (Mount && !Mount->GetRider() && (!Map.HasMap() || Map.GetDistanceTo(FVector2D(Mount->GetActorLocation())) <= 0.0))
		{
			Out.Add({ Mount->GetSpec().Title, EHoeMapMarkKind::Mount, FVector2D(Mount->GetActorLocation()) });
		}
	}
	return Out;
}

const TCHAR* HoeMap::GetArt(EHoeMapMarkKind Kind)
{
	switch (Kind)
	{
		case EHoeMapMarkKind::Station:  return TEXT("MapStation");
		case EHoeMapMarkKind::Town:     return TEXT("MapTown");
		case EHoeMapMarkKind::Village:  return TEXT("MapVillage");
		case EHoeMapMarkKind::Shard:    return TEXT("MapShard");
		case EHoeMapMarkKind::Train:    return TEXT("MapTrain");
		case EHoeMapMarkKind::Goal:     return TEXT("MapGoal");
		case EHoeMapMarkKind::Craft:    return TEXT("MapCraft");
		case EHoeMapMarkKind::Ferry:    return TEXT("MapFerry");
		case EHoeMapMarkKind::Mount:    return TEXT("MapMount");
		case EHoeMapMarkKind::Airship:  return TEXT("MapAirship");
		case EHoeMapMarkKind::AirMast:  return TEXT("MapAirMast");
		default:                    return TEXT("MapLandmark");
	}
}

const TCHAR* HoeMap::GetKindTitle(EHoeMapMarkKind Kind)
{
	switch (Kind)
	{
		case EHoeMapMarkKind::Station:  return TEXT("Станция");
		case EHoeMapMarkKind::Town:     return TEXT("Город, посад");
		case EHoeMapMarkKind::Village:  return TEXT("Посёлок, хутор");
		case EHoeMapMarkKind::Shard:    return TEXT("Осколок");
		case EHoeMapMarkKind::Train:    return TEXT("Вечный Состав");
		case EHoeMapMarkKind::Goal:     return TEXT("Ваша метка");
		case EHoeMapMarkKind::Craft:    return TEXT("Промысел");
		case EHoeMapMarkKind::Ferry:    return TEXT("Паром");
		case EHoeMapMarkKind::Mount:    return TEXT("Ваш транспорт");
		case EHoeMapMarkKind::Airship:  return TEXT("Лайнер");
		case EHoeMapMarkKind::AirMast:  return TEXT("Причальная мачта");
		default:                    return TEXT("Приметное место");
	}
}

FString HoeMap::FormatDistance(double Cm)
{
	if (Cm < 100000.0)
	{
		return FString::Printf(TEXT("%d м"), FMath::RoundToInt32(Cm / 1000.0) * 10);
	}
	return FString::Printf(TEXT("%.1f км"), Cm / 100000.0).Replace(TEXT("."), TEXT(","));
}

void SHoeMap::Construct(const FArguments& InArgs, APawn* InPawn, const AHoeDistrictMap* InMap, TSharedRef<TOptional<FVector2D>> InGoal)
{
	Pawn = InPawn;
	Map = InMap;
	Goal = InGoal;
	OnClose = InArgs._OnClose;
	WallMap = InArgs._WallMap;
	TicketOffice = InArgs._TicketOffice;
	bChoosing = InArgs._WallMap != nullptr || InArgs._TicketOffice != nullptr;
	bFixedSheet = InArgs._FixedSheet;
	SetClipping(EWidgetClipping::ClipToBounds);

	const UHoeHealthComponent* Health = InPawn->FindComponentByClass<UHoeHealthComponent>();
	LastHealth = Health ? Health->GetCurrent() : 0.0f;

	Sheet = MakeBrush(*InMap->MapArt, FVector2D(1024.0, 1024.0));
	Player = MakeBrush(TEXT("MapPlayer"), FVector2D(40.0, 40.0));
	Banner = MakeBrush(TEXT("BannerWest"), FVector2D(920.0, 225.0));
	Paper = MakeBrush(TEXT("Book"), FVector2D(1440.0, 880.0));
	if (Paper)
	{
		Paper->SetUVRegion(FBox2f(FVector2f(0.60f, 0.15f), FVector2f(0.82f, 0.65f)));
	}
	for (const EHoeMapMarkKind Kind : Legend)
	{
		Icons.Add(Kind, MakeBrush(HoeMap::GetArt(Kind), FVector2D(64.0, 64.0)));
	}
	if (const AHoeRailNetwork* Network = AHoeRailNetwork::Find(InPawn->GetWorld()))
	{
		const FTransform ToWorld = Network->GetActorTransform();
		for (const FHoeRailLine& Line : Network->Lines)
		{
			TArray<FVector2D>& Path = Rails.AddDefaulted_GetRef();
			for (int32 Index = 0; Index < Line.Points.Num(); ++Index)
			{
				if (Index % RailStep == 0 || Index == Line.Points.Num() - 1)
				{
					Path.Add(FVector2D(ToWorld.TransformPosition(Line.Points[Index])));
				}
			}
		}
	}
	ShowPlayer();
}

void SHoeMap::ShowPlayer()
{
	// Сразу видно окрестности игрока и соседние провинции, в море оба материка.
	Center = FVector2D(Pawn->GetActorLocation());
	Zoom = bChoosing || Map->IsSeaSheet() ? 1.0 : 2.5;
}

FString SHoeMap::FindStation(const FGeometry& Geometry) const
{
	const FView View = GetView(Geometry);
	FString Found;
	double Best = 26.0;
	for (const FHoeMapItem& Item : Items)
	{
		const double Distance = FVector2D::Distance(View.ToLocal(Item.Location), Mouse);
		if (Item.Kind == EHoeMapMarkKind::Station && View.Contains(Mouse) && Distance < Best)
		{
			Best = Distance;
			Found = Item.Title;
		}
	}
	return Found;
}

void SHoeMap::RefreshPlan()
{
	PlanLines.Reset();
	PlanCm = 0.0;
	PlanMinutes = 0.0;
	if (TicketOffice.IsValid())
	{
		bPointedHere = !Pointed.IsEmpty() && Pointed == TicketOffice->StationTitle;
		return;
	}
	const AHoeTrainMap* Stand = WallMap.Get();
	const AHoeTrainSegment* Train = Stand ? Stand->GetTrainSegment() : nullptr;
	if (!Train)
	{
		return;
	}
	bPointedHere = !Pointed.IsEmpty() && Train->GetTrainState() == EHoeTrainState::Docked && Train->GetStopTitle() == Pointed;
	FHoeTrainPlan Plan;
	if (!bPointedHere && Train->FindPlan(Pointed.IsEmpty() ? Train->GetDestination() : Pointed, Plan))
	{
		PlanLines = Plan.Lines;
		PlanCm = Plan.LengthCm;
		PlanMinutes = Plan.LengthCm / Train->GetCruiseSpeedCm() / 60.0;
	}
}

SHoeMap::FView SHoeMap::GetView(const FGeometry& Geometry) const
{
	FView View;
	const FVector2D Window(Geometry.GetLocalSize());
	const FVector2D Margin(Window.X * 0.035, Window.Y * 0.06);
	View.Min = Margin;
	View.Size = Window - Margin * 2.0;
	View.Center = Center;
	const FVector2D World = Map.IsValid() ? Map->MapSize : FVector2D(1.0, 1.0);
	View.Scale = FMath::Max(1e-9, Zoom * FMath::Min(View.Size.X / World.X, View.Size.Y / World.Y));
	return View;
}

void SHoeMap::ClampCenter(const FGeometry& Geometry)
{
	const AHoeDistrictMap* Data = Map.Get();
	if (!Data)
	{
		return;
	}
	const FView View = GetView(Geometry);
	for (int32 Axis = 0; Axis < 2; ++Axis)
	{
		const double Half = View.Size[Axis] * 0.5 / View.Scale;
		const double Low = Data->MapOrigin[Axis] + Half;
		const double High = Data->MapOrigin[Axis] + Data->MapSize[Axis] - Half;
		Center[Axis] = Low < High ? FMath::Clamp(Center[Axis], Low, High) : (Low + High) * 0.5;
	}
}

const FSlateBrush* SHoeMap::GetBrush(EHoeMapMarkKind Kind) const
{
	const TSharedPtr<FSlateImageBrush>* Found = Icons.Find(Kind);
	return Found ? Found->Get() : nullptr;
}

void SHoeMap::Tick(const FGeometry& Geometry, const double Now, const float Delta)
{
	const APawn* Owner = Pawn.Get();
	const UHoeHealthComponent* Health = Owner ? Owner->FindComponentByClass<UHoeHealthComponent>() : nullptr;
	// Удар закрывает карту, как и книгу.
	if (!Owner || !Map.IsValid() || (Health && (!Health->IsAlive() || Health->GetCurrent() < LastHealth - 0.5f)))
	{
		OnClose.ExecuteIfBound();
		return;
	}
	LastHealth = Health ? Health->GetCurrent() : 0.0f;
	const AActor* ChoosingStand = WallMap.IsValid() ? Cast<AActor>(WallMap.Get()) : Cast<AActor>(TicketOffice.Get());
	if (bChoosing && (!ChoosingStand || FVector::Dist(ChoosingStand->GetActorLocation(), Owner->GetActorLocation()) > WallMapReachCm))
	{
		OnClose.ExecuteIfBound();
		return;
	}
	ClampCenter(Geometry);
	if (Now >= NextGather)
	{
		NextGather = Now + 0.25;
		// Паром вышел в море или подошёл к берегу: лист меняется и в открытом окне.
		const AHoeDistrictMap* Here = bChoosing || bFixedSheet ? nullptr : AHoeDistrictMap::Find(Owner->GetWorld(), Owner->GetActorLocation(), Map.Get());
		if (Here && Here != Map.Get() && Here->HasMap())
		{
			Map = Here;
			Sheet = MakeBrush(*Here->MapArt, FVector2D(1024.0, 1024.0));
			ShowPlayer();
			ClampCenter(Geometry);
		}
		Items = HoeMap::Gather(*Owner->GetWorld(), *Map);
		if (bChoosing)
		{
			Pointed = FindStation(Geometry);
			RefreshPlan();
		}
	}
}

int32 SHoeMap::OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& Culling, FSlateWindowElementList& Out, int32 Layer,
	const FWidgetStyle& WidgetStyle, bool bParentEnabled) const
{
	const APawn* Owner = Pawn.Get();
	const AHoeDistrictMap* Data = Map.Get();
	if (!Owner || !Data)
	{
		return Layer;
	}
	const FView View = GetView(Geometry);
	const TSharedRef<FSlateFontMeasure> Measure = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();

	const auto Box = [&](int32 At, const FVector2D& Min, const FVector2D& Size, const FSlateBrush* Brush, const FLinearColor& Color)
	{
		if (Brush)
		{
			FSlateDrawElement::MakeBox(Out, At, Geometry.ToPaintGeometry(FVector2f(Size), FSlateLayoutTransform(FVector2f(Min))), Brush, ESlateDrawEffect::None, Color);
		}
	};
	const auto Icon = [&](int32 At, const FVector2D& Middle, double Size, const FSlateBrush* Brush)
	{
		Box(At, Middle - FVector2D(Size * 0.5, Size * 0.5), FVector2D(Size, Size), Brush, FLinearColor::White);
	};
	// Align: 0 текст справа от точки, 0.5 по центру. Бумажная кайма помогает читать надпись поверх рисунка.
	const auto Label = [&](int32 At, const FVector2D& Middle, const FString& Text, bool bSign, int32 Size, const FLinearColor& Color, double Align, bool bHalo)
	{
		FSlateFontInfo Font = HoeUiArt::GetFont(bSign, Size);
		if (bHalo)
		{
			Font.OutlineSettings = FFontOutlineSettings(2, MapPaper.CopyWithNewOpacity(0.85f));
		}
		const FVector2D Extent(Measure->Measure(Text, Font));
		FSlateDrawElement::MakeText(Out, At,
			Geometry.ToPaintGeometry(FVector2f(Extent), FSlateLayoutTransform(FVector2f(Middle - FVector2D(Extent.X * Align, Extent.Y * 0.5)))),
			Text, Font, ESlateDrawEffect::None, Color);
	};

	// Тёмный стол и латунная рамка.
	Box(Layer, FVector2D::ZeroVector, FVector2D(Geometry.GetLocalSize()), &Fill, FLinearColor(0.012f, 0.007f, 0.004f, 0.94f));
	Box(Layer + 1, View.Min - FVector2D(MapBorder, MapBorder), View.Size + FVector2D(MapBorder, MapBorder) * 2.0, &Fill, MapBrass);
	Box(Layer + 2, View.Min - FVector2D(3.0, 3.0), View.Size + FVector2D(6.0, 6.0), &Fill, HoeUiArt::Ink);

	Out.PushClip(FSlateClippingZone(Geometry.ToPaintGeometry(FVector2f(View.Size), FSlateLayoutTransform(FVector2f(View.Min)))));
	Box(Layer + 2, View.Min, View.Size, &Fill, FLinearColor(0.49f, 0.44f, 0.33f));
	Box(Layer + 3, View.ToLocal(Data->MapOrigin), Data->MapSize * View.Scale, Sheet.Get(), FLinearColor::White);

	TArray<FVector2f> Points;
	for (const TArray<FVector2D>& Path : Rails)
	{
		// Пути другого материка стоят на своём листе.
		if (Path.IsEmpty() || Data->IsSeaSheet() || Data->GetDistanceTo(Path[0]) > 0.0)
		{
			continue;
		}
		Points.Reset();
		for (const FVector2D& Point : Path)
		{
			Points.Add(FVector2f(View.ToLocal(Point)));
		}
		FSlateDrawElement::MakeLines(Out, Layer + 4, Geometry.ToPaintGeometry(), Points, ESlateDrawEffect::None, HoeUiArt::Ink, true, 4.5f);
		FSlateDrawElement::MakeLines(Out, Layer + 5, Geometry.ToPaintGeometry(), Points, ESlateDrawEffect::None, FLinearColor(0.55f, 0.05f, 0.03f), true, 2.0f);
	}

	// Дорога, которой пойдёт состав.
	for (const int32 Line : PlanLines)
	{
		Points.Reset();
		for (const FVector2D& Point : Rails.IsValidIndex(Line) ? Rails[Line] : TArray<FVector2D>())
		{
			Points.Add(FVector2f(View.ToLocal(Point)));
		}
		FSlateDrawElement::MakeLines(Out, Layer + 5, Geometry.ToPaintGeometry(), Points, ESlateDrawEffect::None, FLinearColor(0.95f, 0.50f, 0.05f), true, 6.0f);
	}
	// Район поиска обведён от руки: точной метки у задания нет.
	const UHoeStoryComponent* Story = Owner->FindComponentByClass<UHoeStoryComponent>();
	FVector2D Area;
	double AreaRadius = 0.0;
	if (Story && Story->GetSearchArea(Area, AreaRadius) && !Data->IsSeaSheet() && Data->GetDistanceTo(Area) <= 0.0)
	{
		const double Reach = FMath::Max(46.0, AreaRadius * View.Scale);
		Points.Reset();
		for (int32 Corner = 0; Corner <= 50; ++Corner)
		{
			const double Angle = UE_DOUBLE_TWO_PI * Corner / 48.0;
			Points.Add(FVector2f(View.ToLocal(Area) + FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * (Reach + Corner * 0.12)));
		}
		FSlateDrawElement::MakeLines(Out, Layer + 8, Geometry.ToPaintGeometry(), Points, ESlateDrawEffect::None, FLinearColor(0.62f, 0.03f, 0.02f), true, 5.0f);
	}
	const AHoeTrainSegment* Train = WallMap.IsValid() ? WallMap->GetTrainSegment() : nullptr;
	const FString Destination = Train ? Train->GetDestination() : TicketOffice.IsValid() ? Pointed : FString();

	// Издали видны провинции, ближе районы.
	if (Zoom < 5.0)
	{
		for (const FHoeMapMark& Title : Data->Provinces)
		{
			Label(Layer + 6, View.ToLocal(Title.Location), Title.Title.ToUpper(), true, 18 + FMath::RoundToInt32(Zoom * 2.0),
				HoeUiArt::Ink.CopyWithNewOpacity(bChoosing ? 0.3f : 1.0f), 0.5, !bChoosing);
		}
	}
	else
	{
		for (const FHoeDistrict& District : Data->Districts)
		{
			const FVector2D At = District.Points.Num() > 0 ? View.ToLocal(District.Points[0]) : FVector2D(-1000.0, -1000.0);
			if (View.Contains(At))
			{
				Label(Layer + 6, At + FVector2D(0.0, 30.0), District.Title, true, 15, HoeUiArt::Ink.CopyWithNewOpacity(0.85f), 0.5, true);
			}
		}
	}

	const FVector2D Here(Owner->GetActorLocation());
	TArray<FHoeMapItem> Shown = Items;
	if (Goal->IsSet())
	{
		Shown.Add({ HoeMap::GetKindTitle(EHoeMapMarkKind::Goal), EHoeMapMarkKind::Goal, Goal->GetValue() });
	}
	const FHoeMapItem* Hovered = nullptr;
	double HoveredDistance = 20.0;
	for (const FHoeMapItem& Item : Shown)
	{
		const FVector2D At = View.ToLocal(Item.Location);
		if (!View.Contains(At) || (Zoom < 2.0 && IsSmallMark(Item.Kind)))
		{
			continue;
		}
		const bool bStation = Item.Kind == EHoeMapMarkKind::Station;
		const bool bMarked = bChoosing && bStation && (Item.Title == Pointed || Item.Title == Destination);
		// Когда выбирают станцию, остальные метки только мешают.
		if (bChoosing && !bStation && Item.Kind != EHoeMapMarkKind::Train)
		{
			continue;
		}
		Icon(Layer + (IsMainMark(Item.Kind) ? 8 : 7), At, GetIconSize(Item.Kind) * (bMarked ? 1.35 : 1.0), GetBrush(Item.Kind));
		if (bStation && (bChoosing || Zoom >= 2.0))
		{
			// Справа вплотную соседняя станция: подпись уходит влево.
			const bool bLeft = Shown.ContainsByPredicate([&](const FHoeMapItem& Other)
			{
				const FVector2D Gap = View.ToLocal(Other.Location) - At;
				return Other.Kind == EHoeMapMarkKind::Station && Gap.X > 1.0 && Gap.X < 130.0 && FMath::Abs(Gap.Y) < 18.0;
			});
			const double Side = bMarked ? 26.0 : 20.0;
			Label(Layer + 8, At + FVector2D(bLeft ? -Side : Side, 0.0), Item.Title, false, bMarked ? 16 : 13,
				bChoosing && Item.Title == Destination ? FLinearColor(0.55f, 0.05f, 0.03f) : HoeUiArt::Ink, bLeft ? 1.0 : 0.0, true);
		}
		const double Distance = FVector2D::Distance(At, Mouse);
		if (Distance < HoveredDistance)
		{
			HoveredDistance = Distance;
			Hovered = &Item;
		}
	}

	if (Player)
	{
		constexpr double Size = 44.0;
		// Стрелка на картинке смотрит вверх, а нулевой поворот в мире смотрит вправо.
		const float Angle = static_cast<float>(FMath::DegreesToRadians(Owner->GetViewRotation().Yaw + 90.0));
		FSlateDrawElement::MakeRotatedBox(Out, Layer + 9,
			Geometry.ToPaintGeometry(FVector2f(Size, Size), FSlateLayoutTransform(FVector2f(View.ToLocal(Here) - FVector2D(Size * 0.5, Size * 0.5)))),
			Player.Get(), ESlateDrawEffect::None, Angle);
	}

	if (Hovered)
	{
		FString Text = FString::Printf(TEXT("%s · %s"), *Hovered->Title, *HoeMap::FormatDistance(FVector2D::Distance(Here, Hovered->Location)));
		if (TicketOffice.IsValid() && Hovered->Title == Pointed)
		{
			const AHoeContinentalDispatcher* Dispatch = AHoeContinentalDispatcher::Find(Owner->GetWorld());
			Text = bPointedHere ? FString::Printf(TEXT("%s · касса этой станции"), *Pointed)
				: Dispatch ? Dispatch->GetNextTrainText(TicketOffice->StationTitle, Pointed) : TEXT("Диспетчерская пока не отвечает");
		}
		else if (bChoosing && Hovered->Title == Pointed)
		{
			Text = bPointedHere ? FString::Printf(TEXT("%s · состав стоит здесь"), *Pointed)
				: PlanCm <= 0.0 ? FString::Printf(TEXT("%s · отсюда нет пути"), *Pointed)
				: FString::Printf(TEXT("%s · путь %s, около %d мин%s"), *Pointed, *HoeMap::FormatDistance(PlanCm), FMath::Max(1, FMath::RoundToInt32(PlanMinutes)),
					Pointed == Destination ? TEXT(" · щелчок снимет назначение") : TEXT(""));
		}
		const FVector2D Extent(Measure->Measure(Text, HoeUiArt::GetFont(false, 14)));
		FVector2D Min = Mouse + FVector2D(18.0, -14.0 - Extent.Y);
		Min.X = FMath::Min(Min.X, View.Min.X + View.Size.X - Extent.X - 24.0);
		Min.Y = FMath::Max(Min.Y, View.Min.Y + 6.0);
		Box(Layer + 15, Min, Extent + FVector2D(20.0, 10.0), &Fill, HoeUiArt::Ink);
		Box(Layer + 16, Min + FVector2D(2.0, 2.0), Extent + FVector2D(16.0, 6.0), &Fill, MapPaper);
		Label(Layer + 17, Min + FVector2D(10.0, 5.0 + Extent.Y * 0.5), Text, false, 14, HoeUiArt::Ink, 0.0, false);
	}
	Out.PopClip();

	// Название материка и район игрока.
	const FVector2D BannerSize(560.0, 137.0);
	const FVector2D BannerMin = View.Min + FVector2D(16.0, 10.0);
	Box(Layer + 10, BannerMin, BannerSize, Banner.Get(), FLinearColor::White);
	Label(Layer + 11, BannerMin + FVector2D(BannerSize.X * 0.5, 58.0), Data->MapTitle, true, 24, HoeUiArt::Ink, 0.5, false);
	const int32 Index = Data->FindDistrict(Owner->GetActorLocation());
	if (bChoosing)
	{
		const FString Caption = TicketOffice.IsValid()
			? FString::Printf(TEXT("Касса «%s»: выберите станцию назначения"), *TicketOffice->StationTitle)
			: Destination.IsEmpty() ? FString(TEXT("Куда вести состав? Выберите станцию")) : FString::Printf(TEXT("Состав идёт к станции «%s»"), *Destination);
		Label(Layer + 11, BannerMin + FVector2D(BannerSize.X * 0.5, 90.0), Caption, false, 13, HoeUiArt::Ink, 0.5, false);
	}
	else if (Data->Districts.IsValidIndex(Index))
	{
		const FHoeDistrict& District = Data->Districts[Index];
		Label(Layer + 11, BannerMin + FVector2D(BannerSize.X * 0.5, 90.0), FString::Printf(TEXT("Вы здесь: %s, %s"), *District.Province, *District.Title),
			false, 11, HoeUiArt::Ink, 0.5, false);
	}

	if (TicketOffice.IsValid())
	{
		const AHoeContinentalDispatcher* Dispatch = AHoeContinentalDispatcher::Find(Owner->GetWorld());
		const FVector2D PanelSize(FMath::Min(1040.0, View.Size.X - 300.0), 190.0);
		const FVector2D PanelMin = View.Min + FVector2D((View.Size.X - PanelSize.X) * 0.5, View.Size.Y - PanelSize.Y - 18.0);
		Box(Layer + 12, PanelMin - FVector2D(3.0, 3.0), PanelSize + FVector2D(6.0, 6.0), &Fill, MapBrass);
		Box(Layer + 13, PanelMin, PanelSize, Paper.Get(), FLinearColor::White);
		const FString To = Pointed.IsEmpty() ? TEXT("станцию назначения") : Pointed;
		Label(Layer + 14, PanelMin + FVector2D(22.0, 24.0), FString::Printf(TEXT("%s → %s"), *TicketOffice->StationTitle, *To), true, 16, HoeUiArt::Ink, 0.0, false);
		const FString Next = !Dispatch ? TEXT("Диспетчерская пока не отвечает") : bPointedHere ? TEXT("Выберите другую станцию") :
			Pointed.IsEmpty() ? TEXT("Щёлкните по станции на карте") : Dispatch->GetNextTrainText(TicketOffice->StationTitle, Pointed);
		Label(Layer + 14, PanelMin + FVector2D(22.0, 52.0), Next, false, 14, FLinearColor(0.42f, 0.08f, 0.025f), 0.0, false);
		if (Dispatch && !Pointed.IsEmpty() && !bPointedHere)
		{
			TArray<FString> Lines;
			Dispatch->GetTimetableText(TicketOffice->StationTitle, Pointed).ParseIntoArrayLines(Lines);
			for (int32 Row = 0; Row < Lines.Num() && Row < 5; ++Row)
			{
				Label(Layer + 14, PanelMin + FVector2D(22.0, 82.0 + 21.0 * Row), Lines[Row], false, 12, HoeUiArt::Ink, 0.0, false);
			}
		}
	}

	// Условные знаки и масштаб.
	constexpr double Row = 34.0;
	const int32 Signs = bChoosing ? 2 : UE_ARRAY_COUNT(Legend);     // поезд и станция стоят в списке первыми
	const FVector2D KeySize(250.0, 100.0 + Row * (Signs + 1));
	const FVector2D KeyMin = View.Min + View.Size - KeySize - FVector2D(18.0, 18.0);
	Box(Layer + 10, KeyMin - FVector2D(4.0, 4.0), KeySize + FVector2D(8.0, 8.0), &Fill, MapBrass);
	Box(Layer + 11, KeyMin, KeySize, Paper.Get(), FLinearColor::White);
	Label(Layer + 12, KeyMin + FVector2D(KeySize.X * 0.5, 24.0), TEXT("УСЛОВНЫЕ ЗНАКИ"), true, 15, HoeUiArt::Ink, 0.5, false);
	FVector2D At = KeyMin + FVector2D(30.0, 60.0);
	Icon(Layer + 12, At, 30.0, Player.Get());
	Label(Layer + 12, At + FVector2D(26.0, 0.0), TEXT("Вы"), false, 13, HoeUiArt::Ink, 0.0, false);
	for (const EHoeMapMarkKind Kind : MakeArrayView(Legend, Signs))
	{
		At.Y += Row;
		Icon(Layer + 12, At, 28.0, GetBrush(Kind));
		Label(Layer + 12, At + FVector2D(26.0, 0.0), HoeMap::GetKindTitle(Kind), false, 13, HoeUiArt::Ink, 0.0, false);
	}
	double Ruler = 20000.0;
	for (const double Step : { 50000.0, 100000.0, 200000.0, 500000.0, 1000000.0 })
	{
		Ruler = Step * View.Scale <= KeySize.X - 44.0 ? Step : Ruler;
	}
	const FVector2D RulerMin(KeyMin.X + 22.0, KeyMin.Y + KeySize.Y - 14.0);
	Box(Layer + 12, RulerMin, FVector2D(Ruler * View.Scale, 4.0), &Fill, HoeUiArt::Ink);
	Label(Layer + 12, RulerMin + FVector2D(0.0, -12.0), HoeMap::FormatDistance(Ruler), false, 11, HoeUiArt::Ink, 0.0, false);

	Label(Layer + 10, FVector2D(Geometry.GetLocalSize().X * 0.5, View.Min.Y + View.Size.Y + MapBorder + 18.0),
		TicketOffice.IsValid() ? TEXT("Щелчок по станции: расписание и ближайший поезд    Колесо: масштаб    Левая кнопка: двигать    E: закрыть")
			: bChoosing ? TEXT("Щелчок по станции: вести туда состав    Колесо: масштаб    Левая кнопка: двигать    Пробел: к себе    E: закрыть")
			: TEXT("Колесо: масштаб    Левая кнопка: двигать    Правая: поставить или снять метку    Пробел: к себе    M: закрыть"), false, 12, MapPaper, 0.5, false);
	return Layer + 17;
}

FReply SHoeMap::OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event)
{
	const FKey Key = Event.GetKey();
	if (Key == EKeys::M || Key == EKeys::Escape || (bChoosing && Key == EKeys::E && !Event.IsRepeat()))
	{
		OnClose.ExecuteIfBound();
	}
	else if (Key == EKeys::SpaceBar && Pawn.IsValid())
	{
		Center = FVector2D(Pawn->GetActorLocation());
		ClampCenter(Geometry);
	}
	// Остальные клавиши до игры не доходят, как у книги.
	return FReply::Handled();
}

FReply SHoeMap::OnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event)
{
	FReply Reply = FReply::Handled().SetUserFocus(SharedThis(this), EFocusCause::Mouse);
	const FView View = GetView(Geometry);
	const FVector2D Local(Geometry.AbsoluteToLocal(Event.GetScreenSpacePosition()));
	if (bChoosing && Event.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		Mouse = Local;
		const FString Station = FindStation(Geometry);
		AHoeCharacter* Character = Cast<AHoeCharacter>(Pawn.Get());
		if (!Station.IsEmpty() && Character && TicketOffice.IsValid())
		{
			Character->ServerUseStand(const_cast<AHoeTicketOffice*>(TicketOffice.Get()), EHoeEconomyOpMode::Acquire, FName(*Station), 0);
			Pointed = Station;
			RefreshPlan();
			return FReply::Handled();
		}
		if (!Station.IsEmpty() && Character && WallMap.IsValid())
		{
			Character->ServerUseStand(const_cast<AHoeTrainMap*>(WallMap.Get()), EHoeEconomyOpMode::Acquire, FName(*Station), 0);
			OnClose.ExecuteIfBound();
			return FReply::Handled();
		}
	}
	if (Event.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		bDragging = true;
		Reply.CaptureMouse(SharedThis(this));
	}
	else if (Event.GetEffectingButton() == EKeys::RightMouseButton && !bChoosing && View.Contains(Local))
	{
		// Щелчок по своей метке снимает её.
		if (Goal->IsSet() && FVector2D::Distance(View.ToLocal(Goal->GetValue()), Local) < 20.0)
		{
			Goal->Reset();
		}
		else
		{
			*Goal = View.ToWorld(Local);
		}
	}
	return Reply;
}

FReply SHoeMap::OnMouseButtonUp(const FGeometry& Geometry, const FPointerEvent& Event)
{
	if (Event.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		bDragging = false;
		return FReply::Handled().ReleaseMouseCapture();
	}
	return FReply::Handled();
}

FReply SHoeMap::OnMouseMove(const FGeometry& Geometry, const FPointerEvent& Event)
{
	const FVector2D Local(Geometry.AbsoluteToLocal(Event.GetScreenSpacePosition()));
	if (bDragging)
	{
		const FVector2D Last(Geometry.AbsoluteToLocal(Event.GetLastScreenSpacePosition()));
		Center -= (Local - Last) / GetView(Geometry).Scale;
		ClampCenter(Geometry);
	}
	Mouse = Local;
	if (bChoosing)
	{
		const FString Station = FindStation(Geometry);
		if (Station != Pointed)
		{
			Pointed = Station;
			RefreshPlan();
		}
	}
	return FReply::Handled();
}

FReply SHoeMap::OnMouseWheel(const FGeometry& Geometry, const FPointerEvent& Event)
{
	// Место под указателем остаётся на месте.
	const FVector2D Local(Geometry.AbsoluteToLocal(Event.GetScreenSpacePosition()));
	const FVector2D Fixed = GetView(Geometry).ToWorld(Local);
	Zoom = FMath::Clamp(Zoom * FMath::Pow(1.25, static_cast<double>(Event.GetWheelDelta())), 1.0, MaxMapZoom);
	Center += Fixed - GetView(Geometry).ToWorld(Local);
	ClampCenter(Geometry);
	return FReply::Handled();
}
