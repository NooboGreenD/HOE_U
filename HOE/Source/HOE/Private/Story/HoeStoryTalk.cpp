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
		{ TEXT("Landed"), TEXT("Пар не ждёт"), TEXT("Найдите кочегара, Пепла Ефима: у путей за головой перрона, рядом с водокачкой"), TEXT("E рядом с Ефимом") },
		{ TEXT("Valve"), TEXT("Пар не ждёт"), TEXT("Стравите пар клапаном рядом с Ефимом"), TEXT("E у клапана, потом сразу отойдите: пар обжигает") },
		{ TEXT("Errand"), TEXT("Латунь под ногами"), TEXT("Вернитесь к Ефиму"), TEXT("E рядом с Ефимом") },
		{ TEXT("Brass"), TEXT("Латунь под ногами"), TEXT("Соберите 4 куска латуни: кучи лома лежат между водокачкой и депо"), TEXT("E у кучи или удар по ней") },
		{ TEXT("Rivet"), TEXT("Латунь под ногами"), TEXT("Сделайте латунную заклёпку на верстаке в посёлке или в третьем вагоне. Нужно 2 латуни"), TEXT("E у верстака, раздел «Детали»") },
		{ TEXT("Deliver"), TEXT("Латунь под ногами"), TEXT("Отнесите заклёпку Ефиму"), TEXT("E рядом с Ефимом") },
		{ TEXT("Walker"), TEXT("Ходок на просеке"), TEXT("Сбейте ходока на просеке к югу от станции, где вас нашли. Идите вдоль путей от головы поезда к хвосту"), TEXT("Левая кнопка: удар, F: блок, Q: парирование, Ctrl: рывок, Tab: сменить оружие") },
		{ TEXT("Beacon"), TEXT("Ходок на просеке"), TEXT("Снимите промер межевой вехи на просеке"), TEXT("E у вехи") },
		{ TEXT("Surveyed"), TEXT("Птицы замолчали"), TEXT("Найдите старое капище за просекой: там растёт живая жила"), TEXT("Капище обведено на карте, M") },
		{ TEXT("Greed"), TEXT("Птицы замолчали"), TEXT("Отколите 3 куска живой жилы у капища. Слушайте звонарей"), TEXT("Удар или E по жиле. Когда птицы смолкнут, будет поздно") },
		{ TEXT("Escape"), TEXT("Птицы замолчали"), TEXT("Тревога! Донесите жилу до станции Бор-Пассаж"), TEXT("Shift: бег, Ctrl: рывок. Драться не обязательно") },
		{ TEXT("Seal"), TEXT("Чужая печать"), TEXT("Покажите насечку Дару: касса в первом вагоне Состава"), TEXT("Состав приходит в Бор-Пассаж по кругу. E рядом с Даром") },
		{ TEXT("Done"), TEXT(""), TEXT(""), TEXT("") },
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
		N.Add("DarSeal", { TEXT("Показывай. Так и думал. Синод напечатал партию лицензий дважды, и твой номер из второй. Первый держатель лежит на кладбище в Подворье Весов."), {
			{ TEXT("Значит, меня шили на мёртвую лицензию?"), "DarSealWhy", NAME_None } } });
		N.Add("DarSealWhy", { TEXT("На мёртвую, чтобы живой не искал. Кто шил, не скажу: не знаю. Зато знаю, что делать с печатью. Решай сам, она твоя."), {
			{ TEXT("Отнести печать Синоду: пусть ищут, кто печатал вторую партию"), NAME_None, "SealSynod" },
			{ TEXT("Оставить номер себе: раз лицензия на мне, она моя"), NAME_None, "SealKeep" },
			{ TEXT("Отдать вам: пусть разбирается Состав"), NAME_None, "SealTrain" } } });
		N.Add("DarDone", { TEXT("Дело закрыто, проезд отработан. Дальше сам: доска с контрактами всегда здесь."), {
			{ TEXT("До встречи"), NAME_None, NAME_None } } });
		N.Add("DarIdle", { TEXT("Контракты на доске, слухи в таверне. Карты, которых не существует, не продаю."), {
			{ TEXT("До встречи"), NAME_None, NAME_None } } });

		N.Add("EfimHello", { TEXT("Стой там. Видишь стрелку? Вот и я вижу. Котёл водой напоили, а лишний пар девать некуда."), {
			{ TEXT("Чем помочь?"), "EfimValve", NAME_None },
			{ TEXT("Это вы водите Состав?"), "EfimTale", NAME_None } } });
		N.Add("EfimTale", { TEXT("Я топлю. Водил другой, хороший был машинист. У Шва пар стравить не успел. С тех пор я клапан проверяю дважды."), {
			{ TEXT("Что делать с клапаном?"), "EfimValve", NAME_None } } });
		N.Add("EfimValve", { TEXT("Поверни и отойди на два шага. Сначала зашипит, потом ударит. Пар не злой, он просто не ждёт."), {
			{ TEXT("Сделаю"), NAME_None, "Steam" } } });
		N.Add("EfimValveWait", { TEXT("Клапан рядом. Повернул, отошёл. Порядок именно такой."), {
			{ TEXT("Понятно"), NAME_None, NAME_None } } });
		N.Add("EfimErrand", { TEXT("Руки целы, уже хорошо. Теперь слушай: травит, потому что заклёпка вылетела. А латунь тут под ногами лежит."), {
			{ TEXT("Где искать?"), "EfimBrass", NAME_None } } });
		N.Add("EfimBrass", { TEXT("Лом свозят к водокачке и депо. Возьми четыре куска: два на заклёпку, два себе. Верстак в посёлке, за вокзалом."), {
			{ TEXT("Будет заклёпка"), NAME_None, "Brass" } } });
		N.Add("EfimWork", { TEXT("Лом у водокачки и депо, верстак в посёлке. Заклёпка нужна одна, но крепкая."), {
			{ TEXT("Иду"), NAME_None, NAME_None } } });
		N.Add("EfimDeliver", { TEXT("Давай сюда. Кривовата, зато держит. И тебе записка от Дара, телеграфом передали."), {
			{ TEXT("Отдать заклёпку и прочитать записку"), "EfimNote", "Rivet" } } });
		N.Add("EfimNote", { TEXT("«Тебя подняли на просеке к югу, у межевой вехи. Там бродит ходок. Сбей его и сними промер. Д. М.» Иди вдоль путей, не промахнёшься."), {
			{ TEXT("Как его бить?"), "EfimFight", NAME_None },
			{ TEXT("Иду"), NAME_None, NAME_None } } });
		N.Add("EfimFight", { TEXT("Не спеши. Он замахнётся, ты отобьёшь или отскочишь, тогда и бей. Дышать не забывай: кто машет без остановки, тот выдыхается первым."), {
			{ TEXT("Запомню"), NAME_None, NAME_None } } });
		N.Add("EfimWalk", { TEXT("Просека на юг, вдоль путей. Веха там одна, ходок, надеюсь, тоже."), {
			{ TEXT("Как его бить?"), "EfimFight", NAME_None },
			{ TEXT("Иду"), NAME_None, NAME_None } } });
		N.Add("EfimShrine", { TEXT("Насечка с твоим номером? Худо. За просекой старое капище, там жила растёт прямо из камня. Кто тебя шил, брал живую жилу там."), {
			{ TEXT("Что там опасного?"), "EfimGreed", NAME_None },
			{ TEXT("Иду"), NAME_None, NAME_None } } });
		N.Add("EfimGreed", { TEXT("Жадность. Возьмёшь лишнего, птицы смолкнут, и бор проснётся. Услышишь тишину, беги к станции, не оглядывайся."), {
			{ TEXT("Запомню"), NAME_None, NAME_None } } });
		N.Add("EfimEscape", { TEXT("Чего встал? Тишина вокруг! Жилу на станцию, потом поговорим."), {
			{ TEXT("Бегу"), NAME_None, NAME_None } } });
		N.Add("EfimSeal", { TEXT("Жилу я пристроил. А с номером тебе к Дару, в Состав. Он телеграмму прислал: ждёт."), {
			{ TEXT("Иду к Дару"), NAME_None, NAME_None } } });
		N.Add("EfimIdle", { TEXT("Котёл дышит, я слушаю. Если у Состава пар пойдёт синий, не спрашивай почему, беги."), {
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
	if (Who == Efim)
	{
		switch (Step)
		{
			case EHoeStoryStep::Efim:    return "EfimHello";
			case EHoeStoryStep::Valve:   return "EfimValveWait";
			case EHoeStoryStep::Errand:  return "EfimErrand";
			case EHoeStoryStep::Brass:
			case EHoeStoryStep::Rivet:   return "EfimWork";
			case EHoeStoryStep::Deliver: return "EfimDeliver";
			case EHoeStoryStep::Walker:
			case EHoeStoryStep::Beacon:  return "EfimWalk";
			case EHoeStoryStep::Shrine:
			case EHoeStoryStep::Greed:   return "EfimShrine";
			case EHoeStoryStep::Escape:  return "EfimEscape";
			case EHoeStoryStep::Seal:    return "EfimSeal";
			default:                     return "EfimIdle";
		}
	}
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
		case EHoeStoryStep::Seal:     return bAgra ? "AgraIdle" : "DarSeal";
		case EHoeStoryStep::Done:     return bAgra ? "AgraIdle" : "DarDone";
		default:                      return bAgra ? "AgraIdle" : "DarIdle";
	}
}
