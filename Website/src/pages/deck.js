// Deck: the slide viewer (js/deck.js does the work). The page header hides once a deck is open.
export default async function mount(ctx) {
  const { root, deck } = ctx;
  const head = root.querySelector('.page-hd');
  return deck.mount(root.querySelector('[data-slot="deck"]'), {
    onChange: (loaded) => { if (head) head.hidden = loaded; },
  });
}
