#pragma once
#include "UI/SHoeDesk.h"
class AHOERailTurntablePrototype;
class SHoeNarrowRailConsole : public SHoeDesk
{
public:
    SLATE_BEGIN_ARGS(SHoeNarrowRailConsole){}
        SLATE_EVENT(FSimpleDelegate,OnClose)
    SLATE_END_ARGS()
    void Construct(const FArguments& Args,AHoeCharacter* Owner,AHOERailTurntablePrototype* InTable);
    virtual FReply OnKeyDown(const FGeometry& Geometry,const FKeyEvent& Key)override;
    virtual void Tick(const FGeometry& Geometry,double Time,float Dt)override;
protected:
    virtual TSharedRef<SWidget> BuildContent(AHoeCharacter& Owner)override;
    virtual FString MakeSignature(const AHoeCharacter& Owner)const override;
private:
    FReply Select(int32 Index);
    FReply Apply();
    TWeakObjectPtr<AHOERailTurntablePrototype> Table;
    int32 Selected=0;
};
