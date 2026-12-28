<?php

declare(strict_types=1);

namespace App\Module\Order\Contract;

use App\Module\Shared\Domain\Money;

final readonly class OrderPlacedNotice
{
    public function __construct(
        public string $orderId,
        public Money $total,
    ) {
    }
}
