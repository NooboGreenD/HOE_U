#include "Story/HoeStoryComponent.h"

// Слова стартовой истории (docs/45). Тон: docs/11 §6. Обращения к игроку без рода: персонаж может быть любым.
namespace
{
	const FHoeStoryStepInfo Steps[] = {
		{ TEXT(""), TEXT(""), TEXT(""), TEXT("") },
		{ TEXT("Wake"), TEXT("Проснулся, плати"), TEXT("Поговорите с Жестянщицей Агрой"), TEXT("E: встать. W, A, S, D: идти, мышь: смотреть. Рядом с Агрой снова E") },
		{ TEXT("Install"), TEXT("Проснулся, плати"), TEXT("Вживите имплант на операционном столе"), TEXT("E у стола, выберите карточку импланта и нажмите «Вживить»") },
		{ TEXT("Bundle"), TEXT("Вещи под расписку"), TEXT("Заберите свои вещи у Агры"), TEXT("E рядом с Агрой") },
		{ TEXT("Dress"), TEXT("Вещи под расписку"), TEXT("Наденьте куртку и возьмите оружие"), TEXT("I: сумка. Двойной щелчок надевает вещь") },
		{ TEXT("Cashier"), TEXT("Человек без билета"), TEXT("Найдите кассира Дара Межевого: первый вагон, через таверну"), TEXT("Shift: бег") },
		{ TEXT("Contract"), TEXT("Человек без билета"), TEXT("Возьмите любой контракт в кассе рядом с Даром"), TEXT("E у доски, выберите контракт и нажмите «Взять»") },
		{ TEXT("Map"), TEXT("Человек без билета"), TEXT("Найдите на карте Бор-Пассаж: Дар обвёл место красным"), TEXT("M: карта, колесо меняет масштаб") },
		{ TEXT("Arrive"), TEXT("Человек без билета"), TEXT("Сойдите с поезда в Бор-Пассаже"), TEXT("Если состав ушёл, станцию выбирают на карте путей в первом вагоне") },
		{ TEXT("Landed"), TEXT(""), TEXT(""), TEXT("") },
		{ TEXT("Skipped"), TEXT(""), TEXT(""), TEXT("") } };
	static_assert(UE_ARRAY_COUNT(Steps) == static_cast<int32>(EHoeStoryStep::Count));

	TMap<FName, FHoeTalkNode> MakeNodes()
	{
		TMap<FName, FHoeTalkNode> N;
		N.Add("AgraWake", { TEXT("Лежи. Ну, сиди, раз уже сидишь. Шов свежий, разойдётся."), {
			{ TEXT("Кто меня шил?"), "AgraWho", NAME_None },
			{ TEXT("Где я?"), "AgraWhere", NAME_None },
			{ TEXT("Я всё это знаю (пропустить обучение)"), "AgraSkip", NAME_None } } });
		N.Add("AgraWhere", { TEXT("Вечный Состав, третий вагон. Обходчик нашёл тебя у путей под Бор-Пассажем. Ни билета, ни бумаг, зато дышишь."), {
			{ TEXT("А шил меня кто?"), "AgraWho", NAME_None } } });
		N.Add("AgraWho", { TEXT("Не я. Я бы ровнее положила. На шве клеймо Синода и номер лицензии. За койку и уголь с тебя причитается, про номер спросишь у Дара."), {
			{ TEXT("Что с имплантом?"), "AgraChoice", NAME_None } } });
		N.Add("AgraChoice", { TEXT("То железо отмерло, я его вынула. Взамен дам одно своё, простое. Выбирай, второго не будет."), {
			{ TEXT("Рука: удар сильнее"), "AgraTable", "ImplGrip" },
			{ TEXT("Нога: прыжок выше"), "AgraTable", "ImplLegSpring" },
			{ TEXT("Глаз: удар точнее, силы возвращаются быстрее"), "AgraTable", "ImplEyeAmber" } } });
		N.Add("AgraTable", { TEXT("Держи, и латунь на скобу. Стол свободен. Вживляют только здесь или в лазарете посёлка, в лесу не вздумай."), {
			{ TEXT("Понятно"), NAME_None, NAME_None } } });
		N.Add("AgraInstall", { TEXT("Стол рядом. Выбери карточку импланта, остальное сделаю я."), {
			{ TEXT("Иду"), NAME_None, NAME_None },
			{ TEXT("Пропустить обучение"), "AgraSkip", NAME_None } } });
		N.Add("AgraBundle", { TEXT("Прижилось. Вот твои вещи: куртка, сапоги, сабля, ружьё, котельный щит. Больше при тебе ничего не было. Распишись."), {
			{ TEXT("Забрать вещи"), "AgraDress", "Bundle" } } });
		N.Add("AgraDress", { TEXT("Куртку на себя, саблю в руку. За дверью бор, там голым рукам не рады."), {
			{ TEXT("Хорошо"), NAME_None, NAME_None },
			{ TEXT("Пропустить обучение"), "AgraSkip", NAME_None } } });
		N.Add("AgraCashier", { TEXT("Дар Межевой сидит в кассе, первый вагон. Иди через таверну и не засиживайся там."), {
			{ TEXT("Иду"), NAME_None, NAME_None },
			{ TEXT("Пропустить обучение"), "AgraSkip", NAME_None } } });
		N.Add("AgraSkip", { TEXT("Тогда не занимай место. Вещи отдам сразу, а про шов разбирайся без меня."), {
			{ TEXT("Остаться и пройти обучение"), NAME_None, NAME_None },
			{ TEXT("Пропустить, вернуться к нему будет нельзя"), NAME_None, "Skip" } } });
		N.Add("AgraIdle", { TEXT("Швы целы? Тогда не стой на проходе. Лечение и импланты на столе."), {
			{ TEXT("До встречи"), NAME_None, NAME_None } } });

		N.Add("DarHello", { TEXT("Билета нет, имени в списке нет, а клеймо казённое. Бывает."), {
			{ TEXT("Чей это номер?"), "DarNumber", NAME_None } } });
		N.Add("DarNumber", { TEXT("Лицензии. По моей описи она уже выдана, и не тебе. Кому, скажу, когда сам разберусь. А проезд пока отработаешь."), {
			{ TEXT("Что за работа?"), "DarBoard", "Hired" } } });
		N.Add("DarBoard", { TEXT("Доска рядом. Бери любой контракт, подпись здесь и здесь. Сделаешь, вернёшься к любой кассе."), {
			{ TEXT("Посмотрю"), NAME_None, NAME_None } } });
		N.Add("DarMap", { TEXT("Теперь карта. Я обвёл место, где тебя подняли. Бор-Пассаж, мимо не пройдёшь."), {
			{ TEXT("Посмотрю"), NAME_None, NAME_None } } });
		N.Add("DarArrive", { TEXT("Сойди в Бор-Пассаже и оглядись. Если состав уйдёт, станцию выберешь на карте путей, вон она на стене."), {
			{ TEXT("Хорошо"), NAME_None, NAME_None } } });
		N.Add("DarEarly", { TEXT("Сначала к Агре, третий вагон. Она не любит, когда уходят не расплатившись."), {
			{ TEXT("Понятно"), NAME_None, NAME_None } } });
		N.Add("DarUndressed", { TEXT("Сначала куртку на себя и оружие в руку. Раздетых в список не вношу."), {
			{ TEXT("Сейчас"), NAME_None, NAME_None } } });
		N.Add("DarIdle", { TEXT("Контракты на доске, слухи в таверне. Карты, которых не существует, не продаю."), {
			{ TEXT("До встречи"), NAME_None, NAME_None } } });
		return N;
	}
}

const FHoeStoryStepInfo& HoeStory::GetInfo(EHoeStoryStep Step)
{
	return Steps[Step < EHoeStoryStep::Count ? static_cast<int32>(Step) : 0];
}

const FHoeTalkNode* HoeStory::FindNode(FName Id)
{
	static const TMap<FName, FHoeTalkNode> Nodes = MakeNodes();
	return Nodes.Find(Id);
}

FName HoeStory::GetOpening(FName Who, EHoeStoryStep Step)
{
	const bool bAgra = Who == Agra;
	switch (Step)
	{
		case EHoeStoryStep::Wake:     return bAgra ? "AgraWake" : "DarEarly";
		case EHoeStoryStep::Install:  return bAgra ? "AgraInstall" : "DarEarly";
		case EHoeStoryStep::Bundle:   return bAgra ? "AgraBundle" : "DarEarly";
		case EHoeStoryStep::Dress:    return bAgra ? "AgraDress" : "DarUndressed";
		case EHoeStoryStep::Cashier:  return bAgra ? "AgraCashier" : "DarHello";
		case EHoeStoryStep::Contract: return bAgra ? "AgraIdle" : "DarBoard";
		case EHoeStoryStep::Map:      return bAgra ? "AgraIdle" : "DarMap";
		case EHoeStoryStep::Arrive:   return bAgra ? "AgraIdle" : "DarArrive";
		default:                      return bAgra ? "AgraIdle" : "DarIdle";
	}
}
