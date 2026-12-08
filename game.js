// ChanceFables: a daily probability puzzle built around the mistakes people really make.
// Built on FablesCore: this file supplies the settings, the puzzle renderer and the checker.

(function () {
  const LETTERS = ['A', 'B', 'C', 'D'];

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k === 'class') node.className = v;
      else if (k === 'onclick') node.addEventListener('click', v);
      else if (k === 'disabled') node.disabled = true;
      else node.setAttribute(k, v);
    }
    for (const c of children.flat()) if (c != null && c !== false) node.append(c);
    return node;
  }

  function render(puzzle, area, play) {
    area.append(
      el('p', { class: 'ch-prompt' }, puzzle.prompt),
      el('ul', { class: 'ch-options', 'aria-label': 'Four choices' }, puzzle.choices.map((text, i) => {
        const tried = play.answers.includes(i);
        const reveal = play.done && i === puzzle.answer;
        return el('li', {}, el('button', {
          type: 'button',
          class: ['ch-option', reveal && 'is-answer', tried && !reveal && 'tried'].filter(Boolean).join(' '),
          disabled: play.done || tried,
          'aria-label': `Choice ${LETTERS[i]}: ${text}${reveal ? ', the answer' : tried ? ', already tried' : ''}`,
          onclick: () => play.submit(i),
        }, el('span', { class: 'ch-letter', 'aria-hidden': 'true' }, LETTERS[i]), el('span', { class: 'ch-text' }, text)));
      })));
  }

  Fables.start({
    game: {
      id: 'chancefables',
      name: 'ChanceFables',
      tagline: 'Is it as likely as it looks?',
      icon: 'icons/icon.svg',
      color: '#115e59',
      colorDark: '#5eead4',
      year: 2026,
      maxAttempts: 2,
      url: 'https://collegeville.github.io/ChanceFables/',
      feedbackUrl: 'https://github.com/Collegeville/ChanceFables/issues/new?title=Puzzle%20{id}%20({serial})', // problem reports, from every puzzle
      version: window.CHANCEFABLES_BANK.version, // stamped by the publish; none when opened from disk
      conceptLabels: {
        basics: 'Counting outcomes',
        complements: 'At least one',
        independence: 'Independence',
        addition: 'Or',
        conditional: 'Given that',
        expectation: 'Expected value',
        bayes: 'Bayes',
        birthday: 'Birthdays and pairs',
        distributions: 'Exactly k of n',
        mixed: 'Mixed',
      },
      help: `
        <h2>How to play</h2>
        <p>Each day brings one question about chance, with four choices. One is right. Each of the other three is exactly what a common mistake gives: adding chances that should multiply, forgetting an overlap, turning a "given that" around.</p>
        <p>You get two tries. Afterwards you see why the right answer is right, which mistake led to each wrong choice, and a one-line moral. Every answer was worked out twice, once by formula and once by counting every outcome.</p>
        <p>Dice, coins and spinners are fair, and separate tosses and rolls are independent, unless a puzzle says otherwise. Puzzles use real numbers unless they say otherwise, and √ always means the principal (non-negative) root.</p>
        <p>ChanceFables is part of the Fables family of games, which keep people sharp at the skills AI now does quickly, so they can still judge its work.</p>`,
      about: `
        <h2>Why these puzzles</h2>
        <p>ChanceFables is a daily puzzle about probability. Each one is built around a mistake that smart people make all the time, and the wrong choices are exactly what those mistakes produce.</p>
        <h2>Why now</h2>
        <p>Risks, test results, forecasts and A/B tests reach us as chances, and AI tools now quote chances with confidence. Whether a chance is right, and whether it answers the question you asked, is still a judgment you have to make yourself.</p>
        <h2>What you'll learn</h2>
        <ol>
          <li><strong>Counting:</strong> list the equally likely outcomes before you count; order matters.</li>
          <li><strong>At least one:</strong> it's 1 minus "none", never a sum.</li>
          <li><strong>Independence:</strong> coins and dice have no memory, and draws without replacement do.</li>
          <li><strong>Given that:</strong> P(A given B) is not P(B given A), and base rates matter.</li>
          <li><strong>Averages:</strong> an expected value needn't be a possible result, and an average isn't a chance.</li>
          <li><strong>Pairs:</strong> coincidences are common because pairs grow much faster than people.</li>
        </ol>`,
    },

    bank: window.CHANCEFABLES_BANK,
    render,
    check(puzzle, answer) {
      return answer === puzzle.answer ? { correct: true, mark: 'hit' } : { correct: false, mark: 'miss' };
    },
  });
})();
