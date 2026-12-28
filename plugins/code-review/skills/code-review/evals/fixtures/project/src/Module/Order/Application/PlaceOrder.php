<?php

declare(strict_types=1);

namespace App\Module\Order\Application;

use App\Module\Order\Domain\Order;

final readonly class PlaceOrder
{
    public function __construct(public Order $order)
    {
    }
}
