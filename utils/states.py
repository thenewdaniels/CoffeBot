from aiogram.fsm.state import StatesGroup, State


class quizIngr(StatesGroup):
    start = State()
    waitingForAnswer = State()
    isRight = State()
    waiting = State()
    waitingForComment = State()
    isRightComment = State()
    waitingExist = State()


class quizReport(StatesGroup):
    start = State()
    waitingForAnswer = State()
    isRight = State()
    waitingForComment = State()
    commentIsRight = State()
    awaiting = State()

class quizCloseReport(StatesGroup):
    start = State()
    process = State()
    waitingForAnswer = State()
    isRight = State()
    waitingForComment = State()
    commentIsRight = State()
    awaiting = State()
    waitingForPhoto = State()
    photoIsRight = State()
    isReportRight = State()

class locationDell(StatesGroup):
    start = State()
    isRightToDell = State()

class locationPick(StatesGroup):
    start = State()
    isRightToDell = State()

class adminMenu(StatesGroup):
    add = State()
    dell = State()
    ingrWaiting = State()
    ingrWaitToAdd = State()
    ingrIsRightAdd = State()
    ingrWaitToDell = State()
    ingrIsRightToDell = State()
    waiting = State()
    ingrWaitToExist = State()
    notifications = State()

class notifications(StatesGroup):
    waiting = State()
    waitingForText = State()
    isNotifRight = State()
    waitingForName = State()
    isNameRight = State()
    waitingPeriod = State()
    waitingSendNow = State()
    waitingSendLater = State()
    waitingSettings = State()
    waitingSave = State()

    waitingSettingsHour = State()
    waitingSettingsDay = State()
    waitingSettingsWeek = State()
    waitingSettingsWeekTime = State()
    waitingSettingsMonth = State()
    waitingSettingsMonthTime = State()

class currentnotif(StatesGroup):
    waitingNow = State()
    waitingChange = State()
    waitingDell = State()

class providerMenu(StatesGroup):
    waitingToAdd = State()
    waitingToDell = State()

class quizProvider(StatesGroup):
    waitingToChooseProvider = State()
    waitingToChooseDate = State()
    waitingToSendPhoto = State()
    waitingIsRight = State()
    awaiting = State()


    start = State()
    waitingForAnswer = State()
    isRight = State()
    waitingForComment = State()
    commentIsRight = State()

class quizPartner(StatesGroup):
    waiting = State()
    waitingToRename = State()
    isRenameRight = State()
    waitingToSetGroup = State()
    isSetGroupRight = State()




