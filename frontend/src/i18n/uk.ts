/** Усі підписи інтерфейсу в одному місці - українською. */

import type {
  AnyOrderStatus,
  DeliveryType,
  InvoiceStatus,
  NotificationChannel,
  PackageSize,
  PaymentMethod,
  UserRole,
  VehicleType,
} from '@/types/api';

export const ROLE_LABELS: Record<UserRole, string> = {
  ADMIN: 'Адміністратор',
  DISPATCHER: 'Диспетчер',
  COURIER: "Кур'єр",
  CUSTOMER: 'Клієнт',
};

export const STATUS_LABELS: Record<AnyOrderStatus, string> = {
  CREATED: 'Створено',
  CONFIRMED: 'Підтверджено',
  WAITING_FOR_COURIER: "Очікує кур'єра",
  CANCELLED: 'Скасовано',
  COURIER_ASSIGNED: "Призначено кур'єра",
  PICKED_UP: 'Забрано',
  IN_TRANSIT: 'У дорозі',
  DELIVERED: 'Доставлено',
  DELIVERY_FAILED: 'Доставка не вдалася',
};

export const DELIVERY_TYPE_LABELS: Record<DeliveryType, string> = {
  STANDARD: 'Звичайна',
  EXPRESS: 'Експрес',
};

export const PACKAGE_SIZE_LABELS: Record<PackageSize, string> = {
  SMALL: 'Малий',
  MEDIUM: 'Середній',
  LARGE: 'Великий',
};

export const INVOICE_STATUS_LABELS: Record<InvoiceStatus, string> = {
  ISSUED: 'Очікує оплати',
  PAID: 'Сплачено',
  CANCELLED: 'Скасовано',
  REFUNDED: 'Повернено',
};

export const PAYMENT_METHOD_LABELS: Record<PaymentMethod, string> = {
  CARD: 'Картка',
  CASH: 'Готівка',
};

export const CHANNEL_LABELS: Record<NotificationChannel, string> = {
  IN_APP: 'У застосунку',
  EMAIL: 'Email',
  SMS: 'SMS',
};

export const VEHICLE_TYPE_LABELS: Record<VehicleType, string> = {
  ON_FOOT: 'Пішки',
  BIKE: 'Велосипед',
  MOPED: 'Мопед',
  CAR: 'Автомобіль',
};

export const t = {
  appName: "Кур'єрська служба",
  appSubtitle: 'Інформаційна система',

  // Навігація
  navDashboard: 'Головна',
  navOrders: 'Замовлення',
  navMyDeliveries: 'Мої доставки',
  navUsers: 'Користувачі',
  navProfile: 'Профіль',
  navLogout: 'Вийти',
  navNewOrder: 'Нове замовлення',
  navRoute: 'Маршрут на сьогодні',
  navMap: 'Карта доставок',
  navTracking: 'Відстежити посилку',
  openMenu: 'Відкрити меню',

  // Загальні дії
  actionSave: 'Зберегти',
  actionCreate: 'Створити',
  actionCancel: 'Скасувати',
  actionClose: 'Закрити',
  actionBack: 'Назад',
  actionEdit: 'Редагувати',
  actionView: 'Переглянути',
  actionRetry: 'Спробувати ще раз',
  actionSearch: 'Пошук',
  actionReset: 'Скинути фільтри',
  actionConfirm: 'Підтвердити',
  actionBlock: 'Заблокувати',
  actionActivate: 'Активувати',
  actionCancelOrder: 'Скасувати замовлення',
  actionChangeStatus: 'Змінити статус',

  // Стани
  loading: 'Завантаження...',
  saving: 'Збереження...',
  emptyTitle: 'Нічого не знайдено',
  errorTitle: 'Не вдалося завантажити дані',
  unknownError: 'Сталася невідома помилка. Спробуйте ще раз',
  networkError: "Немає зв'язку із сервером. Перевірте підключення",

  // Авторизація
  loginTitle: 'Вхід у систему',
  loginSubtitle: 'Введіть email і пароль',
  registerTitle: 'Реєстрація клієнта',
  registerSubtitle: 'Створіть обліковий запис, щоб оформлювати замовлення',
  fieldEmail: 'Email',
  fieldPassword: 'Пароль',
  fieldPasswordRepeat: 'Повторіть пароль',
  fieldNewPassword: 'Новий пароль',
  fieldFirstName: "Ім'я",
  fieldLastName: 'Прізвище',
  fieldPhone: 'Телефон',
  fieldRole: 'Роль',
  fieldStatus: 'Статус',
  submitLogin: 'Увійти',
  submitRegister: 'Зареєструватися',
  haveAccount: 'Уже маєте обліковий запис?',
  noAccount: 'Ще не зареєстровані?',
  goToLogin: 'Увійти',
  goToRegister: 'Зареєструватися',
  leavePasswordEmpty: 'Залиште порожнім, щоб не змінювати пароль',

  // Dashboard
  dashboardTitle: 'Головна',
  dashboardGreeting: 'Вітаємо',
  statTotal: 'Усього замовлень',
  statCreated: 'Нові',
  statConfirmed: 'Підтверджені',
  statWaiting: "Очікують кур'єра",
  statCancelled: 'Скасовані',
  statActive: 'Активні',
  statUsers: 'Користувачів',
  statActiveUsers: 'Активних користувачів',
  recentOrders: 'Останні замовлення',

  // Користувачі
  usersTitle: 'Користувачі',
  usersSubtitle: 'Керування обліковими записами',
  userCreateTitle: 'Новий користувач',
  userEditTitle: 'Редагування користувача',
  usersSearchPlaceholder: "Ім'я, email або телефон",
  filterRole: 'Роль',
  filterStatus: 'Статус',
  statusActive: 'Активний',
  statusBlocked: 'Заблокований',
  allRoles: 'Усі ролі',
  allStatuses: 'Усі статуси',
  confirmBlockTitle: 'Заблокувати користувача?',
  confirmBlockText:
    'Користувач більше не зможе увійти в систему, доки ви не активуєте його обліковий запис.',
  confirmActivateTitle: 'Активувати користувача?',
  confirmActivateText: 'Користувач знову зможе входити в систему.',
  userCreated: 'Користувача створено',
  userUpdated: 'Дані користувача збережено',
  userStatusChanged: 'Статус облікового запису змінено',

  // Замовлення
  ordersTitle: 'Замовлення',
  myOrdersTitle: 'Мої замовлення',
  orderCreateTitle: 'Нове замовлення',
  orderEditTitle: 'Редагування замовлення',
  orderDetailTitle: 'Замовлення',
  ordersSearchPlaceholder: "Номер, телефон або ім'я",
  filterDeliveryType: 'Тип доставки',
  filterDateFrom: 'Дата доставки від',
  filterDateTo: 'Дата доставки до',
  allStatusesOrder: 'Усі статуси',
  allDeliveryTypes: 'Усі типи',
  ordersEmpty: 'Замовлень поки немає',
  ordersEmptyFiltered: 'За обраними фільтрами замовлень не знайдено',

  colTrackingNumber: 'Номер',
  colCustomer: 'Клієнт',
  colPickupAddress: 'Адреса отримання',
  colDeliveryAddress: 'Адреса доставки',
  colDeliveryType: 'Тип доставки',
  colDesiredDate: 'Бажана дата',
  colStatus: 'Статус',
  colCreatedAt: 'Створено',
  colActions: 'Дії',
  colName: "Ім'я",
  colEmail: 'Email',
  colPhone: 'Телефон',
  colRole: 'Роль',

  sectionSender: 'Відправник і місце отримання',
  sectionRecipient: 'Одержувач і місце доставки',
  sectionPackage: 'Відправлення',
  sectionExtra: 'Додатково',

  fieldSenderName: "Ім'я відправника",
  fieldSenderPhone: 'Телефон відправника',
  fieldPickupAddress: 'Адреса отримання',
  fieldRecipientName: "Ім'я одержувача",
  fieldRecipientPhone: 'Телефон одержувача',
  fieldDeliveryAddress: 'Адреса доставки',
  fieldPackageDescription: 'Опис відправлення',
  fieldPackageWeight: 'Вага, кг',
  fieldPackageSize: 'Розмір',
  fieldDeliveryType: 'Тип доставки',
  fieldDesiredDate: 'Бажана дата доставки',
  fieldComment: 'Коментар',
  fieldCustomer: 'Клієнт',

  orderCreated: 'Замовлення створено',
  orderUpdated: 'Замовлення збережено',
  orderCancelled: 'Замовлення скасовано',
  orderStatusChanged: 'Статус замовлення змінено',
  confirmCancelTitle: 'Скасувати замовлення?',
  confirmCancelText: 'Скасоване замовлення не можна буде відновити або відредагувати.',
  cancelReason: 'Причина скасування',
  statusChangeTitle: 'Зміна статусу',
  statusChangeComment: 'Коментар до зміни',
  newStatus: 'Новий статус',
  noStatusAvailable: 'Для цього замовлення немає доступних переходів статусу',
  historyTitle: 'Історія статусів',
  historyEmpty: 'Записів історії немає',
  historyChangedBy: 'Змінив',
  historySystem: 'Система',

  // Профіль
  profileTitle: 'Мій профіль',
  profileSubtitle: 'Особисті дані й пароль',
  profileUpdated: 'Профіль оновлено',
  profileEmailHint: 'Email змінює лише адміністратор',

  // Профіль кур'єра
  courierProfileTitle: "Профіль кур'єра",
  courierProfileUpdated: "Профіль кур'єра оновлено",
  fieldVehicleType: 'Транспорт',
  fieldWorkZone: 'Зона роботи',
  fieldShiftStart: 'Початок зміни',
  fieldShiftEnd: 'Кінець зміни',
  fieldMaxDailyOrders: 'Максимум замовлень на день',

  // Призначення кур'єра
  actionAssignCourier: "Призначити кур'єра",
  assignCourierTitle: "Призначити кур'єра",
  assignCourierLabel: "Кур'єр",
  courierAssigned: "Кур'єра призначено",
  noCouriersAvailable: "Немає активних кур'єрів",
  fieldCourier: "Кур'єр",
  colCourier: "Кур'єр",
  notAssigned: 'Не призначено',

  // Статуси доставки (дії кур'єра)
  actionMarkPickedUp: 'Забрано',
  actionMarkInTransit: 'У дорозі',
  actionMarkDelivered: 'Доставлено',
  actionMarkFailed: 'Невдала доставка',
  deliveryFailureReason: 'Причина невдалої доставки',

  // Маршрут кур'єра
  routeTitle: 'Маршрут на сьогодні',
  routeSubtitle:
    'Порядок зупинок за найближчим сусідом, зупинка - заберіть відправлення, доставка - привезіть одержувачу',
  routeEmpty: 'На сьогодні немає активних доставок',
  routeTotalDistance: 'Орієнтовна довжина маршруту',
  routeStagePickup: 'Забрати відправлення',
  routeStageDelivery: 'Доставити одержувачу',
  routeNoCoordinates: 'Частина адрес не має визначених координат і не показана на карті',

  // Карта доставок
  mapTitle: 'Карта доставок',
  mapSubtitle: 'Активні замовлення з відомими координатами',
  mapEmpty: 'Немає активних замовлень із координатами',

  // Публічне відстеження
  trackingTitle: 'Відстежити посилку',
  trackingSubtitle: 'Введіть номер відстеження - вхід у систему не потрібен',
  trackingPlaceholder: 'Наприклад, LDC-2026-000001',
  trackingButton: 'Відстежити',
  trackingNotFound: 'Замовлення з таким номером не знайдено. Перевірте правильність номера',
  trackingBackToSite: 'Увійти в систему',

  // --- Частина 3 ---
  fieldTime: 'Час',
  navTariffs: 'Тарифи',
  navInvoices: 'Рахунки',
  navAnalytics: 'Аналітика',
  navNotifications: 'Сповіщення',

  // Вартість і рахунок
  fieldPrice: 'Вартість доставки',
  fieldDistance: 'Відстань',
  fieldPayment: 'Оплата',
  colPrice: 'Вартість',
  colPayment: 'Оплата',
  quoteTitle: 'Орієнтовна вартість',
  quoteHint: 'Заповніть вагу й адреси - вартість розрахується автоматично',
  quoteBase: 'Базова ставка',
  quoteWeight: 'За вагу',
  quoteDistance: 'За відстань',
  quoteSize: 'Коефіцієнт розміру',
  quoteDelivery: 'Коефіцієнт експрес-доставки',
  quoteTotal: 'До сплати',
  quoteEstimated: 'Адреси не вдалося визначити на карті - відстань прийнята за 5 км',
  invoiceTitle: 'Рахунок',
  invoiceOpen: 'Рахунок',
  invoicePrint: 'Друкувати',
  invoiceNumber: 'Номер рахунку',
  invoiceDate: 'Дата виставлення',
  invoicePaidAt: 'Дата оплати',
  invoiceTransaction: 'Транзакція',
  invoicePayer: 'Платник',
  invoiceService: 'Послуга',
  invoiceServiceText: "Кур'єрська доставка",
  invoiceTotal: 'Разом до сплати',
  invoiceTestNote:
    'Навчальний проєкт: оплата працює в тестовому режимі, реальні гроші не списуються.',
  invoicesTitle: 'Рахунки',
  invoicesSubtitle: 'Рахунки за доставку та їхній стан',
  invoicesEmpty: 'Рахунків поки немає',
  allInvoiceStatuses: 'Усі стани',

  // Оплата
  payTitle: 'Оплата замовлення',
  payByCard: 'Оплатити карткою',
  payCash: 'Прийняти готівку',
  payCardNumber: 'Номер картки',
  payCardHolder: "Ім'я власника",
  payExpiry: 'Термін дії (ММ/РР)',
  payCvv: 'CVV',
  payAmount: 'Сума до сплати',
  payTestHint:
    'Тестовий режим: картка 4242 4242 4242 4242 проходить, 4000 0000 0000 0002 - відхиляється банком. Дані картки не зберігаються.',
  paySubmit: 'Сплатити',
  paySuccess: 'Оплата пройшла успішно',
  payCashConfirm: 'Підтвердити отримання готівки',
  payCashSuccess: 'Оплату готівкою зафіксовано',

  // Тарифи
  tariffsTitle: 'Тарифна сітка',
  tariffsSubtitle:
    'Вартість = (база + вага × ціна за кг + відстань × ціна за км) × розмір × тип доставки',
  tariffBaseFee: 'Базова ставка, грн',
  tariffPerKg: 'Ціна за кг, грн',
  tariffPerKm: 'Ціна за км, грн',
  tariffSmall: 'Коефіцієнт: малий',
  tariffMedium: 'Коефіцієнт: середній',
  tariffLarge: 'Коефіцієнт: великий',
  tariffExpress: 'Коефіцієнт: експрес',
  tariffMin: 'Мінімальна вартість, грн',
  tariffSaved: 'Тарифи збережено',
  tariffReadOnly: 'Змінювати тарифи може лише адміністратор',
  tariffCalcTitle: 'Калькулятор',
  tariffCalcWeight: 'Вага, кг',
  tariffCalcDistance: 'Відстань, км',

  // Сповіщення
  notificationsTitle: 'Сповіщення',
  notificationsSubtitle: 'Події за вашими замовленнями',
  notificationsEmpty: 'Сповіщень поки немає',
  notificationsTabApp: 'У застосунку',
  notificationsTabLog: 'Журнал email та SMS',
  notificationsReadAll: 'Позначити все прочитаним',
  notificationsLogHint:
    'Email надсилається, якщо на сервері налаштовано SMTP; SMS у навчальній версії імітуються. Статус «Імітація» означає, що повідомлення лише записано в журнал.',
  notificationStatusSent: 'Надіслано',
  notificationStatusSimulated: 'Імітація',
  notificationStatusFailed: 'Помилка',
  notificationOpenOrder: 'До замовлення',

  // Підтвердження доставки
  deliverTitle: 'Підтвердження доставки',
  deliverAction: 'Підтвердити доставку',
  deliverRecipient: "Ім'я того, хто отримав",
  deliverSignature: 'Підпис одержувача',
  deliverSignatureHint: 'Попросіть одержувача розписатися пальцем або мишею',
  deliverClear: 'Очистити',
  deliverPhoto: 'Фото вручення',
  deliverAddPhoto: 'Додати фото',
  deliverNote: 'Примітка',
  deliverNeedProof: 'Додайте підпис або фото вручення',
  deliverDone: 'Доставку підтверджено',
  proofTitle: 'Підтвердження вручення',
  proofReceivedBy: 'Отримав',
  proofSignature: 'Підпис',
  proofPhoto: 'Фото',

  // Призначення кур'єра
  suggestTitle: "Рекомендовані кур'єри",
  suggestBest: 'Найкращий',
  suggestAssign: 'Призначити',
  suggestNotEligible: 'Не підходить',
  suggestScore: 'балів',
  suggestLoad: 'Навантаження',
  suggestAuto: 'Автопризначення',
  autoAssignDone: 'Автопризначення виконано',
  autoAssignAll: 'Автопризначити чергу',
  autoAssignAllDone: 'Призначено замовлень',
  autoAssignSkipped: 'Не вдалося призначити',

  // Маршрут по дорогах
  routeByRoad: 'По дорогах',
  routeStraight: 'По прямій (OSRM недоступний)',
  routeDuration: 'Час у дорозі',
  routeSource: 'Побудова маршруту',

  // Аналітика
  analyticsTitle: 'Аналітика',
  analyticsSubtitle: "Навантаження, виручка та ефективність кур'єрів",
  analyticsPeriodFrom: 'З',
  analyticsPeriodTo: 'По',
  analyticsExportOrders: 'Експорт замовлень (CSV)',
  analyticsExportCouriers: "Експорт кур'єрів (CSV)",
  analyticsTotal: 'Замовлень',
  analyticsActive: 'У роботі зараз',
  analyticsDelivered: 'Доставлено',
  analyticsFailed: 'Невдало',
  analyticsCancelled: 'Скасовано',
  analyticsSuccessRate: 'Успішність доставок',
  analyticsAvgTime: 'Середній час доставки',
  analyticsAvgPrice: 'Середній чек',
  analyticsBilled: 'Виставлено рахунків',
  analyticsPaid: 'Отримано оплат',
  analyticsByDay: 'Замовлення за днями',
  analyticsRevenueByDay: 'Виручка за днями',
  analyticsByHour: 'Навантаження за годинами доби',
  analyticsByStatus: 'За статусами',
  analyticsCouriers: "KPI кур'єрів",
  analyticsColCourier: "Кур'єр",
  analyticsColAssigned: 'Призначено',
  analyticsColDelivered: 'Доставлено',
  analyticsColFailed: 'Невдало',
  analyticsColActive: 'У роботі',
  analyticsColRate: 'Успішність',
  analyticsColTime: 'Сер. час',
  analyticsColRevenue: 'Виручка',
  analyticsExported: 'Файл завантажено',

  // Сторінки помилок
  forbiddenTitle: 'Доступ заборонено',
  forbiddenText: 'У вашої ролі немає прав на цю сторінку.',
  notFoundTitle: 'Сторінку не знайдено',
  notFoundText: 'Можливо, адресу введено з помилкою або сторінку видалено.',
  goHome: 'На головну',

  // Пагінація
  rowsPerPage: 'Рядків на сторінці',
  paginationOf: 'з',
} as const;
