// Shows the news of the story through the interface: letters on paper, tips at the side, events and the competition as questions.
// The part between the guards is skipped while the interface is not in the project; the signals of AWYStory still work then.
#include "Story/WYStory.h"
#include "Game/WYGame.h"
#if __has_include("UI/WYHud.h")
#include "UI/WYHud.h"

void AWYStory::ShowMail(const wy::Mail& Mail)
{
	wy::ui::Interface* Screens = AWYHud::Interface(this);
	if (!Screens) return;
	if (Mail.kind == wy::MailKind::Tip || Mail.kind == wy::MailKind::Post)
	{
		wy::Note Note;
		Note.title = Mail.title;
		Note.text = Mail.text;
		Screens->notify(Note);
	}
	else Screens->letter(Mail.title, Mail.text, wy::info(Mail.from).name);
	Story->readMail(Mail.id);
}

void AWYStory::ShowAchievement(const wy::AchievementInfo& Achievement)
{
	wy::ui::Interface* Screens = AWYHud::Interface(this);
	if (!Screens) return;
	wy::Note Note;
	Note.tone = wy::Tone::Good;
	Note.title = std::string("Prestatie: ") + Achievement.title;
	Note.text = Achievement.text;
	Screens->notify(Note);
}

void AWYStory::ShowEvent()
{
	wy::ui::Interface* Screens = AWYHud::Interface(this);
	const wy::EventInfo* Event = Story->event();
	if (!Screens || !Event || !Game) return;
	std::vector<wy::ui::Choice> Choices;
	for (int32 Index = 0; Index < Story->choiceCount(); Index++)
	{
		const std::string Reason = Story->canChoose(Game->GetSim(), Index);
		Choices.push_back({Story->choiceLabel(Index), Reason, Reason.empty()});
	}
	const TWeakObjectPtr<AWYStory> Weak(this);
	Screens->ask(Event->title, Story->eventText(), Choices, [Weak](int Choice)
	{
		// When an answer is refused the event stays open, and is asked again at the next step.
		if (AWYStory* Self = Weak.Get(); Self && !Self->Choose(Choice)) Self->bEventTold = false;
	});
}

void AWYStory::ShowCompetition()
{
	wy::ui::Interface* Screens = AWYHud::Interface(this);
	const TArray<wy::BottleLot> Wines = CompetitionWines();
	if (!Screens || Wines.Num() == 0) return;
	std::vector<wy::ui::Choice> Choices;
	std::vector<int> Lots;
	for (int32 Index = 0; Index < FMath::Min(3, Wines.Num()); Index++)
	{
		const wy::BottleLot& Lot = Wines[Index];
		Choices.push_back({std::string(wy::info(Lot.variety).name) + " " + std::to_string(Lot.vintage),
			std::to_string(FMath::RoundToInt(Lot.quality)) + " punten, " + std::to_string(Lot.count) + " flessen op voorraad"});
		Lots.push_back(Lot.id);
	}
	Choices.push_back({"Nu nog niet", "Kies je zelf niets, dan stuurt Josiane op 15 januari je beste wijn in"});
	const TWeakObjectPtr<AWYStory> Weak(this);
	Screens->ask("Concours des Vins de Valmoret", "De jury proeft op 15 januari. Welke wijn stuur je in? Het kost je drie flessen.", Choices, [Weak, Lots](int Choice)
	{
		if (AWYStory* Self = Weak.Get(); Self && Choice < (int)Lots.size()) Self->EnterCompetition(Lots[(size_t)Choice]);
	});
}
#else
void AWYStory::ShowMail(const wy::Mail&) {}
void AWYStory::ShowAchievement(const wy::AchievementInfo&) {}
void AWYStory::ShowEvent() {}
void AWYStory::ShowCompetition() {}
#endif
