import type { Language } from "../types/session";

type Strings = Record<string, string>;

const STRINGS: Record<Language, Strings> = {
  en: {
    greeting: "Hello",
    intro: "has prepared this guide to help you understand your upcoming procedure.",
    takeYourTime: "Take your time. There's no rush.",
    iAmReady: "I'm ready to learn more",
    step: "Step {n} of 3",
    seeBeforeAgain: "See before again",
    iHaveQuestions: "I have questions",
    askAnything: "Ask me anything",
    askMeAnything: "Ask me anything",
    noQuestionTooSmall: "No question is too small. I'm here to help you feel prepared.",
    suggestedHeader: "Here are some questions other patients have found helpful:",
    placeholder: "Type your question here...",
    send: "Ask",
    reviewVisuals: "Review the visuals",
    personalNoteTitle: "A note from your care team",
    speakToCompanion: "Speak to your companion",
    listening: "Listening...",
    stop: "Stop",
    transcript: "You said",
    nextStage: "Continue",
    educationalNotice: "Calmami provides general information to help you feel prepared. For questions about your case, please speak with your surgical team.",
  },
  fr: {
    greeting: "Bonjour",
    intro: "a préparé ce guide pour vous aider à comprendre votre intervention.",
    takeYourTime: "Prenez votre temps. Rien ne presse.",
    iAmReady: "Je suis prêt·e à en savoir plus",
    step: "Étape {n} sur 3",
    seeBeforeAgain: "Revoir l'étape précédente",
    iHaveQuestions: "J'ai des questions",
    askAnything: "Posez-moi vos questions",
    askMeAnything: "Posez-moi vos questions",
    noQuestionTooSmall: "Aucune question n'est trop petite. Je suis là pour vous aider à vous sentir préparé·e.",
    suggestedHeader: "Voici quelques questions souvent posées :",
    placeholder: "Tapez votre question ici...",
    send: "Demander",
    reviewVisuals: "Revoir les visuels",
    personalNoteTitle: "Un mot de votre équipe soignante",
    speakToCompanion: "Parlez à votre compagnon",
    listening: "Écoute...",
    stop: "Arrêter",
    transcript: "Vous avez dit",
    nextStage: "Continuer",
    educationalNotice: "Calmami est un support éducatif pour vous aider à vous sentir préparé·e. Pour toute question sur votre cas, parlez-en à votre équipe chirurgicale.",
  },
};

export function t(lang: Language, key: keyof typeof STRINGS["en"], vars?: Record<string, string | number>): string {
  let s = STRINGS[lang][key] || STRINGS.en[key] || String(key);
  if (vars) for (const k of Object.keys(vars)) s = s.replace(`{${k}}`, String(vars[k]));
  return s;
}
