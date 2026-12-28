<?php

declare(strict_types=1);

namespace App\Module\Shared\Domain;

use InvalidArgumentException;

final readonly class Money
{
    public function __construct(
        public int $cents,
        public string $currency,
    ) {
        if ($cents < 0) {
            throw new InvalidArgumentException('An amount cannot be negative.');
        }
    }
}
