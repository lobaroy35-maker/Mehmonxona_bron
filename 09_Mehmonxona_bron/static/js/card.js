const API_URL = "/api/rooms/";

function renderItem(room) {
  const card = el("article", "room");
  const photo = el("div", "room-photo");
  if (room.photo) {
    const image = el("img");
    image.src = room.photo;
    image.alt = "";
    photo.append(image);
  }
  photo.append(el("span", "", room.number));
  const body = el("div", "room-body");
  const price = el("p", "price", `${money(room.price_per_night)} `);
  price.append(el("small", "", "/ kecha"));
  body.append(
    el("p", "room-type", `${room.room_type_name} · ${room.capacity} kishilik`),
    el("h2", "", `${room.number}-xona, ${room.floor}-qavat`),
    el("p", "room-text", room.description),
    price,
  );
  card.append(photo, body);
  return card;
}
