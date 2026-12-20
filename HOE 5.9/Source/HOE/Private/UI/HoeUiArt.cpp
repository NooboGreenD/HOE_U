#include "UI/HoeUiArt.h"

#include "Engine/Texture2D.h"
#include "Styling/CoreStyle.h"

UTexture2D* HoeUiArt::Get(const TCHAR* Name)
{
	const FString Path = FString::Printf(TEXT("/Game/HOE/Art/UI/T_UI_%s.T_UI_%s"), Name, Name);
	UTexture2D* Texture = FindObject<UTexture2D>(nullptr, *Path);
	if (!Texture)
	{
		Texture = LoadObject<UTexture2D>(nullptr, *Path);
	}
	if (Texture && !Texture->IsRooted())
	{
		Texture->AddToRoot();
	}
	return Texture;
}

FSlateFontInfo HoeUiArt::GetFont(bool bSign, int32 Size)
{
	return FCoreStyle::GetDefaultFontStyle(bSign ? "BoldCondensed" : "Regular", Size);
}
